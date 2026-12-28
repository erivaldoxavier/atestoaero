from datetime import timedelta
import io
import json
from pathlib import Path
import re
import uuid
import zipfile

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import FlightLogForm, OperatorDocumentForm
from .models import AuditEvent, FlightLog, PesticideLabel, Drone, OperatorDocument, audit
from .regulatory import REGULATORY_SCHEMA_VERSION, regulatory_report_payload, validate_audit_chain
from .services import (
    aviation_compliance_ica_100_40,
    certificate_integrity,
    enqueue_flight_log_processing,
    geographic_evidence,
    institutional_dossier_pdf_bytes,
    regulatory_compliance_matrix,
)


def _visible_flights(user):
    qs = FlightLog.objects.select_related("drone", "pesticide_label", "certificate", "drift_risk")
    if user.is_superuser:
        return qs
    return qs.filter(created_by=user)


def _visible_documents(user):
    qs = OperatorDocument.objects.select_related("owner")
    if user.is_superuser:
        return qs
    return qs.filter(owner=user)


def _visible_drones(user):
    qs = Drone.objects.filter(active=True).select_related("owner")
    if user.is_superuser:
        return qs
    return qs.filter(owner=user)


def _public_flights():
    now = timezone.now()
    return FlightLog.objects.filter(public_status="published", public_expires_at__gt=now)


def _extract_verification_id(raw_value):
    value = (raw_value or "").strip()
    match = re.search(r"[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{12}", value)
    if not match:
        return None
    candidate = match.group(0)
    try:
        return uuid.UUID(candidate)
    except ValueError:
        return None


def _verification_url_for_request(request, flight_log):
    return request.build_absolute_uri(reverse("verify", args=[str(flight_log.verification_id)]))


def public_consultation(request):
    verification_code = ""
    error = ""
    if request.method == "POST":
        verification_code = request.POST.get("verification_code", "")
        verification_id = _extract_verification_id(verification_code)
        if verification_id is None:
            error = "Informe um codigo de verificacao valido."
        elif not _public_flights().filter(verification_id=verification_id).exists():
            error = "Atestado nao encontrado para o codigo informado."
        else:
            return redirect("verify", verification_id=str(verification_id))
    return render(
        request,
        "core/public_consultation.html",
        {
            "verification_code": verification_code,
            "error": error,
        },
    )


@login_required
def dashboard(request):
    visible = _visible_flights(request.user)
    flights = visible.all()[:50]
    totals = {
        "total": visible.count(),
        "green": visible.filter(conformity_status="green").count(),
        "yellow": visible.filter(conformity_status="yellow").count(),
        "red": visible.filter(conformity_status="red").count(),
        "ai_high_risk": visible.filter(drift_risk__level__in=["high", "critical"]).count(),
    }
    today = timezone.localdate()
    alert_limit = today + timedelta(days=30)
    documents = _visible_documents(request.user)
    document_alerts = documents.filter(
        Q(expires_at__lt=today) | Q(expires_at__gte=today, expires_at__lte=alert_limit)
    ).order_by("expires_at")[:8]
    document_totals = {
        "total": documents.count(),
        "expired": documents.filter(expires_at__lt=today).count(),
        "expiring": documents.filter(expires_at__gte=today, expires_at__lte=alert_limit).count(),
    }
    return render(
        request,
        "core/dashboard.html",
        {
            "flights": flights,
            "totals": totals,
            "document_alerts": document_alerts,
            "document_totals": document_totals,
        },
    )


@login_required
def dashboard_rows(request):
    flights = _visible_flights(request.user).all()[:50]
    return render(request, "core/_flight_rows.html", {"flights": flights})


@login_required
def upload(request):
    if not _visible_drones(request.user).exists() or PesticideLabel.objects.count() == 0:
        return render(request, "core/setup_required.html")

    result = None
    if request.method == "POST":
        form = FlightLogForm(request.POST, request.FILES, owner=request.user)
        if form.is_valid():
            flight_log = form.save(commit=False)
            flight_log.created_by = request.user
            flight_log.save()
            audit("flight_log_uploaded", flight_log, {"file": flight_log.original_file.name}, actor=request.user)
            enqueue_flight_log_processing(flight_log, actor=request.user)
            return redirect("flight_detail", verification_id=str(flight_log.verification_id))
    else:
        form = FlightLogForm(owner=request.user)
    return render(request, "core/upload.html", {"form": form, "result": result})


@login_required
def documents(request):
    docs = list(_visible_documents(request.user))
    document_totals = {
        "total": len(docs),
        "valid": sum(1 for item in docs if item.status == "valid"),
        "expiring": sum(1 for item in docs if item.status == "expiring"),
        "expired": sum(1 for item in docs if item.status == "expired"),
        "unknown": sum(1 for item in docs if item.status == "unknown"),
    }
    return render(request, "core/documents.html", {"documents": docs, "document_totals": document_totals})


@login_required
def document_create(request):
    if request.method == "POST":
        form = OperatorDocumentForm(request.POST, request.FILES, owner=request.user)
        if form.is_valid():
            document = form.save(commit=False)
            document.owner = request.user
            document.save()
            if document.file:
                document.file_sha256 = document.calculate_file_hash()
                document.save(update_fields=["file_sha256", "updated_at"])
            audit(
                "operator_document_created",
                document,
                {
                    "document_type": document.document_type,
                    "title": document.title,
                    "expires_at": document.expires_at,
                    "file_sha256": document.file_sha256,
                },
                actor=request.user,
            )
            return redirect("documents")
    else:
        form = OperatorDocumentForm(owner=request.user)
    return render(request, "core/document_form.html", {"form": form, "mode": "new"})


@login_required
def document_edit(request, pk):
    document = get_object_or_404(_visible_documents(request.user), pk=pk)
    if request.method == "POST":
        form = OperatorDocumentForm(request.POST, request.FILES, instance=document, owner=request.user)
        if form.is_valid():
            document = form.save()
            if document.file:
                file_hash = document.calculate_file_hash()
                if document.file_sha256 != file_hash:
                    document.file_sha256 = file_hash
                    document.save(update_fields=["file_sha256", "updated_at"])
            audit(
                "operator_document_updated",
                document,
                {
                    "document_type": document.document_type,
                    "title": document.title,
                    "expires_at": document.expires_at,
                    "file_sha256": document.file_sha256,
                },
                actor=request.user,
            )
            return redirect("documents")
    else:
        form = OperatorDocumentForm(instance=document, owner=request.user)
    return render(request, "core/document_form.html", {"form": form, "document": document, "mode": "edit"})


@login_required
def document_download(request, pk):
    document = get_object_or_404(_visible_documents(request.user), pk=pk)
    if not document.file:
        raise Http404
    document.file.open("rb")
    filename = Path(document.file.name).name
    response = FileResponse(document.file.file, content_type="application/octet-stream")
    response["Content-Disposition"] = f'inline; filename="{filename}"'
    return response


def verify(request, verification_id):
    flight_log = get_object_or_404(
        _public_flights().select_related("drone", "pesticide_label", "certificate"),
        verification_id=verification_id,
    )
    certificate = getattr(flight_log, "certificate", None)
    document_statuses = list(flight_log.document_evidence.values_list("status", flat=True))
    public_record = {
        "verification_id": str(flight_log.verification_id),
        "issued_at": certificate.created_at if certificate else flight_log.updated_at,
        "expires_at": flight_log.public_expires_at,
        "conformity_status": flight_log.conformity_status,
        "conformity_label": flight_log.get_conformity_status_display(),
        "activity_type": flight_log.get_activity_type_display(),
        "crop": flight_log.crop or flight_log.pesticide_label.crop,
        "treated_area_ha": flight_log.treated_area_ha,
        "drone_model": flight_log.drone.model,
        "source_format": flight_log.extracted_summary.get("source_format", ""),
        "original_sha256": flight_log.original_sha256,
        "document_summary": {
            "total": len(document_statuses),
            "valid": document_statuses.count("valid"),
            "attention": sum(status in {"expiring", "expired", "missing", "unknown"} for status in document_statuses),
        },
        "certificate": None,
    }
    if certificate:
        public_record["certificate"] = {
            "data_sha256": certificate.data_sha256,
            "pdf_sha256": certificate.pdf_sha256,
            "provider": certificate.signature_provider_label,
            "status": certificate.signature_status_label,
            "is_demo": certificate.is_signature_demo,
            "protocol": certificate.signature_protocol,
            "signed_at": certificate.signed_at,
        }
    return render(
        request,
        "core/verify.html",
        {
            "record": public_record,
            "verification_url": _verification_url_for_request(request, flight_log),
        },
    )


@login_required
def certificate_pdf(request, verification_id):
    flight_log = get_object_or_404(
        _visible_flights(request.user).select_related("certificate"),
        verification_id=verification_id,
        certificate__isnull=False,
    )
    pdf_file = flight_log.certificate.pdf
    pdf_file.open("rb")
    response = FileResponse(pdf_file.file, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="atestoaero-{flight_log.verification_id}.pdf"'
    return response


@login_required
@require_POST
def publish_flight(request, verification_id):
    flight_log = get_object_or_404(_visible_flights(request.user), verification_id=verification_id)
    if flight_log.status != "processed" or not hasattr(flight_log, "certificate"):
        messages.error(request, "O voo precisa estar processado e possuir certificado antes da publicação.")
        return redirect("flight_detail", verification_id=verification_id)

    now = timezone.now()
    ttl_days = max(1, int(getattr(settings, "PUBLIC_LINK_TTL_DAYS", 90)))
    flight_log.public_status = "published"
    flight_log.published_at = now
    flight_log.public_expires_at = now + timedelta(days=ttl_days)
    flight_log.save(update_fields=["public_status", "published_at", "public_expires_at", "updated_at"])
    audit(
        "flight_publication_enabled",
        flight_log,
        {"expires_at": flight_log.public_expires_at},
        actor=request.user,
    )
    messages.success(request, f"Consulta pública ativada por {ttl_days} dias.")
    return redirect("flight_detail", verification_id=verification_id)


@login_required
@require_POST
def revoke_flight(request, verification_id):
    flight_log = get_object_or_404(_visible_flights(request.user), verification_id=verification_id)
    flight_log.public_status = "revoked"
    flight_log.public_expires_at = timezone.now()
    flight_log.save(update_fields=["public_status", "public_expires_at", "updated_at"])
    audit("flight_publication_revoked", flight_log, {}, actor=request.user)
    messages.success(request, "Consulta pública revogada.")
    return redirect("flight_detail", verification_id=verification_id)


def flight_detail(request, verification_id):
    if not request.user.is_authenticated:
        return redirect("verify", verification_id=verification_id)

    visible = _visible_flights(request.user)
    flight_log = get_object_or_404(
        visible.select_related("drone", "pesticide_label", "compliance_check", "certificate", "drift_risk").prefetch_related(
            "document_evidence"
        ),
        verification_id=verification_id,
    )
    geo = geographic_evidence(flight_log)
    document_evidence = list(flight_log.document_evidence.all())
    regulatory_matrix = regulatory_compliance_matrix(
        flight_log,
        document_evidence=document_evidence,
        geo=geo,
        certificate=getattr(flight_log, "certificate", None),
    )
    return render(
        request,
        "core/detail.html",
        {
            "flight": flight_log,
            "geo": geo,
            "map_points": geo["map_points"],
            "document_evidence": document_evidence,
            "regulatory_matrix": regulatory_matrix,
            "public_link_ttl_days": settings.PUBLIC_LINK_TTL_DAYS,
        },
    )


@login_required
def flight_dossier(request, verification_id):
    visible = _visible_flights(request.user)
    flight_log = get_object_or_404(
        visible.select_related("drone", "pesticide_label", "compliance_check", "certificate", "drift_risk").prefetch_related(
            "document_evidence", "telemetry_points"
        ),
        verification_id=verification_id,
    )
    audit_events = AuditEvent.objects.filter(object_type="FlightLog", object_id=str(flight_log.pk)).order_by(
        "created_at", "id"
    )
    certificate = getattr(flight_log, "certificate", None)
    integrity = certificate_integrity(certificate) if certificate else None
    geo = geographic_evidence(flight_log)
    document_evidence = list(flight_log.document_evidence.all())
    aviation_compliance = aviation_compliance_ica_100_40(
        flight_log, document_evidence=document_evidence, geo=geo
    )
    regulatory_matrix = regulatory_compliance_matrix(
        flight_log,
        document_evidence=document_evidence,
        geo=geo,
        certificate=certificate,
    )
    document_totals = {
        "total": len(document_evidence),
        "valid": sum(1 for item in document_evidence if item.status == "valid"),
        "expiring": sum(1 for item in document_evidence if item.status == "expiring"),
        "expired": sum(1 for item in document_evidence if item.status == "expired"),
        "missing": sum(1 for item in document_evidence if item.status == "missing"),
        "unknown": sum(1 for item in document_evidence if item.status == "unknown"),
    }
    blockers = document_totals["expired"] + document_totals["missing"]
    warnings = document_totals["expiring"] + document_totals["unknown"]
    if flight_log.conformity_status == "red" or blockers or (integrity and not integrity["is_valid"]):
        dossier_status = "requires_attention"
        dossier_label = "Requer atencao"
    elif flight_log.conformity_status == "yellow" or warnings or not integrity:
        dossier_status = "attention"
        dossier_label = "Com ressalvas"
    else:
        dossier_status = "ready"
        dossier_label = "Pronto para demonstracao"

    return render(
        request,
        "core/dossier.html",
        {
            "flight": flight_log,
            "certificate": certificate,
            "integrity": integrity,
            "verification_url": _verification_url_for_request(request, flight_log),
            "geo": geo,
            "map_points": geo["map_points"],
            "document_evidence": document_evidence,
            "document_totals": document_totals,
            "audit_events": audit_events,
            "audit_chain": validate_audit_chain(),
            "aviation_compliance": aviation_compliance,
            "regulatory_matrix": regulatory_matrix,
            "schema_version": REGULATORY_SCHEMA_VERSION,
            "dossier_status": dossier_status,
            "dossier_label": dossier_label,
        },
    )


@login_required
def flight_dossier_pdf(request, verification_id):
    visible = _visible_flights(request.user)
    flight_log = get_object_or_404(
        visible.select_related("drone", "pesticide_label", "compliance_check", "certificate", "drift_risk").prefetch_related(
            "document_evidence", "telemetry_points"
        ),
        verification_id=verification_id,
    )
    pdf_bytes = institutional_dossier_pdf_bytes(
        flight_log,
        verification_url=_verification_url_for_request(request, flight_log),
    )
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="dossie-regulatorio-voo-atestoaero-{flight_log.verification_id}.pdf"'
    return response


@login_required
def flight_processing_status(request, verification_id):
    visible = _visible_flights(request.user)
    flight_log = get_object_or_404(
        visible.select_related("certificate"),
        verification_id=verification_id,
    )
    return render(request, "core/_flight_processing_status.html", {"flight": flight_log})


@login_required
def regulatory_report(request, verification_id):
    visible = _visible_flights(request.user)
    flight_log = get_object_or_404(
        visible.select_related("drone", "pesticide_label", "compliance_check", "certificate", "drift_risk").prefetch_related(
            "document_evidence", "telemetry_points"
        ),
        verification_id=verification_id,
    )
    payload = regulatory_report_payload(flight_log)
    response = HttpResponse(
        json.dumps(payload, cls=DjangoJSONEncoder, indent=2, ensure_ascii=False),
        content_type="application/json; charset=utf-8",
    )
    response["Content-Disposition"] = f'attachment; filename="atestoaero-{flight_log.verification_id}.json"'
    return response


@login_required
def regulatory_package(request, verification_id):
    visible = _visible_flights(request.user)
    flight_log = get_object_or_404(
        visible.select_related("drone", "pesticide_label", "compliance_check", "certificate", "drift_risk").prefetch_related(
            "document_evidence", "telemetry_points"
        ),
        verification_id=verification_id,
    )
    payload = regulatory_report_payload(flight_log)
    json_bytes = json.dumps(payload, cls=DjangoJSONEncoder, indent=2, ensure_ascii=False).encode("utf-8")
    readme = _regulatory_package_readme(flight_log).encode("utf-8")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("LEIA-ME.txt", readme)
        archive.writestr(f"relatorio-regulatorio-{flight_log.verification_id}.json", json_bytes)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="pacote-regulatorio-atestoaero-{flight_log.verification_id}.zip"'
    return response


def _regulatory_package_readme(flight_log):
    return (
        "Pacote Regulatório AtestoAero\n"
        "=============================\n\n"
        f"Código de verificação: {flight_log.verification_id}\n"
        f"Operador: {flight_log.operator_name}\n"
        f"Fazenda/talhão: {flight_log.farm_name} / {flight_log.field_name or '-'}\n"
        f"Produto: {flight_log.pesticide_label.name}\n"
        f"Drone: {flight_log.drone.model} - {flight_log.drone.serial_number}\n\n"
        "Conteúdo do pacote:\n"
        "- LEIA-ME.txt: resumo executivo deste pacote.\n"
        "- relatorio-regulatorio-<codigo>.json: pacote técnico completo com voo, telemetria, matriz regulatória, hashes, assinatura e auditoria.\n\n"
        "Observação:\n"
        "Este pacote organiza evidências para auditoria e apresentação institucional. Ele não substitui licenças, autorizações, homologações ou validações formais exigidas pelos órgãos competentes.\n"
    )
