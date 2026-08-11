import hashlib
import json

from django.utils import timezone

from .models import AuditEvent
from .services import (
    aviation_compliance_ica_100_40,
    certificate_integrity,
    drift_risk_payload,
    geographic_evidence,
    operation_record_payload,
    pesticide_label_payload,
    regulatory_compliance_matrix,
)


REGULATORY_SCHEMA_VERSION = "2026-08-10.v5-matriz-regulatoria-oficial"


def audit_event_hash(event):
    canonical = json.dumps(
        {
            "created_at": event.created_at.isoformat(),
            "actor_id": event.actor_id,
            "action": event.action,
            "object_type": event.object_type,
            "object_id": event.object_id,
            "payload": event.payload,
            "previous_hash": event.previous_hash,
        },
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_audit_chain(limit=None, strict=False):
    events = AuditEvent.objects.select_related("actor").order_by("id")
    if limit:
        events = events[:limit]

    previous_hash = ""
    checked = 0
    failures = []
    warnings = []
    last_hash = ""

    for event in events:
        checked += 1
        expected_hash = audit_event_hash(event)
        if event.previous_hash != previous_hash:
            failures.append(
                {
                    "event_id": event.pk,
                    "type": "previous_hash",
                    "expected": previous_hash,
                    "actual": event.previous_hash,
                }
            )
        if event.event_hash != expected_hash:
            is_legacy_root = checked == 1 and not event.previous_hash and not previous_hash
            if is_legacy_root and not strict:
                warnings.append(
                    {
                        "event_id": event.pk,
                        "type": "legacy_root_event_hash",
                        "expected": expected_hash,
                        "actual": event.event_hash,
                    }
                )
            else:
                failures.append(
                    {
                        "event_id": event.pk,
                        "type": "event_hash",
                        "expected": expected_hash,
                        "actual": event.event_hash,
                    }
                )
        previous_hash = event.event_hash
        last_hash = event.event_hash

    return {
        "checked": checked,
        "is_valid": not failures,
        "failures": failures,
        "warnings": warnings,
        "last_hash": last_hash,
    }


def regulatory_report_payload(flight_log):
    certificate = getattr(flight_log, "certificate", None)
    integrity = certificate_integrity(certificate) if certificate else None
    geo = geographic_evidence(flight_log)
    audit_events = list(
        AuditEvent.objects.filter(object_type="FlightLog", object_id=str(flight_log.pk)).order_by("created_at", "id")
    )

    return {
        "schema_version": REGULATORY_SCHEMA_VERSION,
        "generated_at": timezone.now(),
        "purpose": "Dossie regulatorio AtestoAero para auditoria de conformidade de deriva e evidencias aeronáuticas.",
        "flight": {
            "verification_id": str(flight_log.verification_id),
            "created_at": flight_log.created_at,
            "operator_name": flight_log.operator_name,
            "farm_name": flight_log.farm_name,
            "field_name": flight_log.field_name,
            "status": flight_log.status,
            "conformity_status": flight_log.conformity_status,
            "original_sha256": flight_log.original_sha256,
            "weather": {
                "wind_speed_kmh": flight_log.wind_speed_kmh,
                "wind_direction_deg": flight_log.wind_direction_deg,
                "temperature_c": flight_log.temperature_c,
                "relative_humidity_pct": flight_log.relative_humidity_pct,
                "water_body_distance_m": flight_log.water_body_distance_m,
            },
            "extracted_summary": flight_log.extracted_summary,
        },
        "operation_record_mapa_298_2021": operation_record_payload(flight_log),
        "aviation_compliance_ica_100_40": aviation_compliance_ica_100_40(
            flight_log,
            document_evidence=list(flight_log.document_evidence.all()),
            geo=geo,
        ),
        "regulatory_compliance_matrix": regulatory_compliance_matrix(
            flight_log,
            document_evidence=list(flight_log.document_evidence.all()),
            geo=geo,
            certificate=certificate,
        ),
        "drift_risk_prediction": drift_risk_payload(getattr(flight_log, "drift_risk", None)),
        "drone": {
            "nickname": flight_log.drone.nickname,
            "model": flight_log.drone.model,
            "serial_number": flight_log.drone.serial_number,
            "anac_registration": flight_log.drone.anac_registration,
        },
        "pesticide_label": pesticide_label_payload(flight_log.pesticide_label),
        "compliance": _compliance_payload(flight_log),
        "document_evidence": [_document_payload(item) for item in flight_log.document_evidence.all()],
        "geographic_evidence": geo,
        "certificate": _certificate_payload(certificate, integrity),
        "audit_chain": validate_audit_chain(),
        "flight_audit_events": [_audit_payload(event) for event in audit_events],
    }


def _compliance_payload(flight_log):
    check = getattr(flight_log, "compliance_check", None)
    if not check:
        return None
    return {
        "status": check.status,
        "summary": check.summary,
        "evaluated_rules": check.evaluated_rules,
        "suggestions": check.suggestions,
        "created_at": check.created_at,
    }


def _document_payload(item):
    return {
        "document_type": item.document_type,
        "document_type_label": item.get_document_type_display(),
        "title": item.title,
        "identifier": item.identifier,
        "issuer": item.issuer,
        "issued_at": item.issued_at,
        "expires_at": item.expires_at,
        "file_sha256": item.file_sha256,
        "status": item.status,
        "status_label": item.get_status_display(),
        "operation_date": item.operation_date,
        "captured_at": item.captured_at,
    }


def _certificate_payload(certificate, integrity):
    if not certificate:
        return None
    return {
        "data_sha256": certificate.data_sha256,
        "pdf_sha256": certificate.pdf_sha256,
        "signature_provider": certificate.signature_provider,
        "signature_provider_label": certificate.signature_provider_label,
        "signature_protocol": certificate.signature_protocol,
        "signature_status": certificate.signature_status,
        "signature_status_label": certificate.get_signature_status_display(),
        "signature_environment": certificate.signature_environment,
        "signature_environment_label": certificate.signature_environment_label,
        "signature_evidence_label": certificate.signature_evidence_label,
        "signature_operation_id": certificate.signature_operation_id,
        "signature_operation_document_hash": certificate.signature_operation_document_hash,
        "signature_operation_document_name": certificate.signature_operation_document_name,
        "signature_response_mode": certificate.signature_response_mode,
        "signature_metadata": certificate.signature_metadata,
        "signature_error": certificate.signature_error,
        "signed_at": certificate.signed_at,
        "created_at": certificate.created_at,
        "integrity": integrity,
    }


def _audit_payload(event):
    return {
        "id": event.pk,
        "created_at": event.created_at,
        "actor_id": event.actor_id,
        "action": event.action,
        "object_type": event.object_type,
        "object_id": event.object_id,
        "payload": event.payload,
        "previous_hash": event.previous_hash,
        "event_hash": event.event_hash,
    }
