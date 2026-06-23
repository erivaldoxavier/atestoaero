import csv
import hashlib
import io
import json
import shlex
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import dateparse, timezone
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import (
    Certificate,
    ComplianceCheck,
    FlightDocumentEvidence,
    FlightLog,
    OperatorDocument,
    TelemetryPoint,
    audit,
)
from .signatures import SignatureError, get_signature_provider


ALIASES = {
    "timestamp": ["timestamp", "time", "datetime", "data_hora", "datahora"],
    "latitude": ["latitude", "lat", "gps_latitude"],
    "longitude": ["longitude", "lon", "lng", "gps_longitude"],
    "altitude_m": ["altitude_m", "altitude", "height", "height_m"],
    "speed_kmh": ["speed_kmh", "speed", "velocidade", "velocity"],
    "swath_width_m": ["swath_width_m", "swath_width", "swath", "largura_faixa"],
    "flow_l_min": ["flow_l_min", "flow", "vazao", "rate"],
    "pressure_bar": ["pressure_bar", "pressure", "pressao"],
}


def process_flight_log(flight_log):
    try:
        rows, summary = parse_telemetry_file(flight_log.original_file)
        flight_log.original_sha256 = flight_log.calculate_file_hash()
        flight_log.extracted_summary = summary
        flight_log.processing_error = ""
        flight_log.save(update_fields=["original_sha256", "extracted_summary", "processing_error", "updated_at"])

        TelemetryPoint.objects.filter(flight_log=flight_log).delete()
        TelemetryPoint.objects.bulk_create([TelemetryPoint(flight_log=flight_log, **row) for row in rows], batch_size=1000)

        check = evaluate_compliance(flight_log)
        flight_log = FlightLog.objects.select_related("drone", "pesticide_label", "compliance_check").get(
            pk=flight_log.pk
        )
        document_evidence = snapshot_operator_documents(flight_log)
        cert = generate_certificate(flight_log, check)
        flight_log.status = "processed"
        flight_log.save(update_fields=["status", "updated_at"])
        audit(
            "flight_log_processed",
            flight_log,
            {
                "points": len(rows),
                "original_sha256": flight_log.original_sha256,
                "operation_record": operation_record_payload(flight_log),
                "compliance": check.status,
                "document_evidence": _document_evidence_payload(document_evidence),
                "pdf_sha256": cert.pdf_sha256,
                "signature_provider": cert.signature_provider,
                "signature_protocol": cert.signature_protocol,
                "signature_status": cert.signature_status,
            },
            actor=flight_log.created_by,
        )
    except Exception as exc:
        flight_log.status = "failed"
        flight_log.processing_error = str(exc)
        flight_log.save(update_fields=["status", "processing_error", "updated_at"])
        audit("flight_log_failed", flight_log, {"error": str(exc)}, actor=flight_log.created_by)
        raise


def enqueue_flight_log_processing(flight_log, actor=None):
    from django_q.tasks import async_task

    flight_log.status = "processing"
    flight_log.processing_error = ""
    flight_log.save(update_fields=["status", "processing_error", "updated_at"])
    task_id = async_task("atestoaero.core.tasks.process_flight_log_task", flight_log.pk)
    flight_log.processing_task_id = task_id
    flight_log.save(update_fields=["processing_task_id", "updated_at"])
    audit(
        "flight_log_processing_queued",
        flight_log,
        {"task_id": task_id},
        actor=actor or flight_log.created_by,
    )
    return task_id


def parse_telemetry_file(file_field):
    filename = file_field.name or ""
    file_field.open("rb")
    try:
        raw = file_field.read()
    finally:
        file_field.close()

    if _looks_like_kml(filename, raw):
        return _parse_kml_telemetry(raw)

    source_format = "csv-text"
    if _looks_like_dji_dat(filename, raw):
        text = _decode_dji_dat(filename, raw)
        source_format = "dji-dat-decoded"
    else:
        text = raw.decode("utf-8-sig", errors="replace")

    return _parse_csv_telemetry(text, source_format)


def _parse_csv_telemetry(text, source_format):
    delimiter = _detect_delimiter(text)
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not reader.fieldnames:
        raise ValueError("Arquivo sem cabecalho de telemetria.")

    source_by_target = _map_headers(reader.fieldnames)
    for required in ["timestamp", "latitude", "longitude"]:
        if required not in source_by_target:
            raise ValueError(f"Campo obrigatorio ausente: {required}.")

    rows = []
    for item in reader:
        parsed = _parse_row(item, source_by_target)
        if parsed:
            rows.append(parsed)
    if not rows:
        raise ValueError("Nenhum ponto valido encontrado no arquivo.")

    summary = _telemetry_summary(rows, source_format)
    return rows, summary


def _looks_like_kml(filename, raw):
    suffix = Path(filename).suffix.lower()
    sample = raw[:512].lstrip().lower()
    return suffix == ".kml" or (sample.startswith(b"<?xml") and b"<kml" in sample[:256]) or sample.startswith(b"<kml")


def _parse_kml_telemetry(raw):
    text = raw.decode("utf-8-sig", errors="replace")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError(f"KML invalido: {exc}") from exc

    track_rows = _kml_track_rows(root)
    if track_rows:
        return _kml_summary(track_rows, "dji-cloud-kml", "kml_when")

    coordinate_rows = _kml_coordinate_rows(root)
    if coordinate_rows:
        return _kml_summary(coordinate_rows, "dji-cloud-kml", "synthetic_sequence")

    raise ValueError("KML sem coordenadas reconheciveis. Exporte trilha/rota com LineString ou gx:Track.")


def _kml_track_rows(root):
    whens = []
    coords = []
    for node in root.iter():
        local_name = _xml_local_name(node.tag)
        if local_name == "when" and node.text:
            parsed = dateparse.parse_datetime(node.text.strip())
            if parsed is not None:
                if timezone.is_naive(parsed):
                    parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
                whens.append(parsed)
        elif local_name == "coord" and node.text:
            coord = _parse_kml_space_coord(node.text)
            if coord:
                coords.append(coord)

    rows = []
    for index, coord in enumerate(coords):
        timestamp = whens[index] if index < len(whens) else timezone.now() + timedelta(seconds=index)
        rows.append(_kml_row(timestamp, coord))
    return rows


def _kml_coordinate_rows(root):
    rows = []
    base = timezone.now()
    for node in root.iter():
        if _xml_local_name(node.tag) != "coordinates" or not node.text:
            continue
        for coord_text in node.text.split():
            coord = _parse_kml_comma_coord(coord_text)
            if coord:
                rows.append(_kml_row(base + timedelta(seconds=len(rows)), coord))
    return rows


def _kml_row(timestamp, coord):
    longitude, latitude, altitude = coord
    return {
        "timestamp": timestamp,
        "latitude": latitude,
        "longitude": longitude,
        "altitude_m": altitude,
        "speed_kmh": None,
        "swath_width_m": None,
        "flow_l_min": None,
        "pressure_bar": None,
    }


def _parse_kml_space_coord(value):
    parts = value.strip().split()
    if len(parts) < 2:
        return None
    longitude = _decimal(parts[0])
    latitude = _decimal(parts[1])
    altitude = _decimal(parts[2]) if len(parts) > 2 else None
    if longitude is None or latitude is None:
        return None
    return longitude, latitude, altitude


def _parse_kml_comma_coord(value):
    parts = value.strip().split(",")
    if len(parts) < 2:
        return None
    longitude = _decimal(parts[0])
    latitude = _decimal(parts[1])
    altitude = _decimal(parts[2]) if len(parts) > 2 else None
    if longitude is None or latitude is None:
        return None
    return longitude, latitude, altitude


def _kml_summary(rows, source_format, timestamp_source):
    summary = _telemetry_summary(rows, source_format)
    summary["timestamp_source"] = timestamp_source
    if timestamp_source == "synthetic_sequence":
        summary["warning"] = (
            "KML sem timestamps por ponto. Horarios sinteticos usados apenas para ordenar a trilha; "
            "use CSV/API para telemetria operacional completa."
        )
    return rows, summary


def _telemetry_summary(rows, source_format):
    speeds = [row["speed_kmh"] for row in rows if row.get("speed_kmh") is not None]
    flows = [row["flow_l_min"] for row in rows if row.get("flow_l_min") is not None]
    return {
        "source_format": source_format,
        "point_count": len(rows),
        "started_at": rows[0]["timestamp"].isoformat(),
        "finished_at": rows[-1]["timestamp"].isoformat(),
        "avg_speed_kmh": str(sum(speeds) / len(speeds)) if speeds else None,
        "avg_flow_l_min": str(sum(flows) / len(flows)) if flows else None,
        "bounds": {
            "min_latitude": str(min(row["latitude"] for row in rows)),
            "max_latitude": str(max(row["latitude"] for row in rows)),
            "min_longitude": str(min(row["longitude"] for row in rows)),
            "max_longitude": str(max(row["longitude"] for row in rows)),
        },
    }


def _xml_local_name(tag):
    return tag.rsplit("}", 1)[-1]


def _looks_like_dji_dat(filename, raw):
    suffix = Path(filename).suffix.lower()
    return suffix == ".dat" or b"\x00" in raw[:2048]


def _decode_dji_dat(filename, raw):
    command_template = getattr(settings, "DJI_DAT_DECODER_COMMAND", "")
    timeout = getattr(settings, "DJI_DAT_DECODER_TIMEOUT", 120)
    if not command_template:
        raise ValueError(
            "DAT binario DJI detectado. Configure DJI_DAT_DECODER_COMMAND com um decoder homologado "
            "que converta o arquivo Agras para CSV/TXT de telemetria."
        )

    suffix = Path(filename).suffix or ".DAT"
    with tempfile.TemporaryDirectory(prefix="atestoaero-dji-") as tmpdir:
        input_path = Path(tmpdir) / f"input{suffix}"
        output_path = Path(tmpdir) / "decoded.csv"
        input_path.write_bytes(raw)
        command = command_template.format(input=str(input_path), output=str(output_path))
        try:
            result = subprocess.run(
                shlex.split(command),
                capture_output=True,
                check=False,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError(f"Decoder DJI .DAT excedeu o tempo limite de {timeout}s.") from exc
        except OSError as exc:
            raise ValueError(f"Falha ao executar decoder DJI .DAT: {exc}") from exc

        if result.returncode != 0:
            details = (result.stderr or result.stdout or "").strip()
            raise ValueError(f"Decoder DJI .DAT retornou codigo {result.returncode}: {details}")

        if output_path.exists():
            return output_path.read_text(encoding="utf-8-sig", errors="replace")
        if result.stdout.strip():
            return result.stdout
        raise ValueError("Decoder DJI .DAT nao gerou CSV/TXT em stdout nem no arquivo {output}.")


def evaluate_compliance(flight_log):
    label = flight_log.pesticide_label
    rules = []
    suggestions = []
    severity = 0

    severity = max(severity, _range_rule(rules, suggestions, "vento", flight_log.wind_speed_kmh, label.min_wind_speed_kmh, label.max_wind_speed_kmh, "km/h", "Ajustar janela de aplicacao conforme vento permitido em bula."))
    severity = max(severity, _max_rule(rules, suggestions, "temperatura", flight_log.temperature_c, label.max_temperature_c, "C", "Reprogramar aplicacao fora do pico de temperatura."))
    severity = max(severity, _min_rule(rules, suggestions, "umidade_relativa", flight_log.relative_humidity_pct, label.min_relative_humidity_pct, "%", "Aguardar recuperacao da umidade relativa."))
    severity = max(severity, _min_rule(rules, suggestions, "distancia_corpo_dagua", flight_log.water_body_distance_m, label.water_body_buffer_m, "m", "Revisar faixa de seguranca e mapa do talhao."))

    if severity >= 2:
        status = "red"
        summary = "Operacao fora de limite critico cadastrado."
    elif severity == 1:
        status = "yellow"
        summary = "Operacao exige atencao tecnica e justificativa."
    else:
        status = "green"
        summary = "Operacao compativel com os limites cadastrados."

    check, _ = ComplianceCheck.objects.update_or_create(
        flight_log=flight_log,
        defaults={"status": status, "summary": summary, "evaluated_rules": rules, "suggestions": suggestions},
    )
    flight_log.conformity_status = status
    flight_log.save(update_fields=["conformity_status", "updated_at"])
    return check


REQUIRED_DOCUMENT_TYPES = ["cafir", "insurance", "anac_license", "drone_registration"]


def snapshot_operator_documents(flight_log):
    operation_date = _flight_operation_date(flight_log)
    FlightDocumentEvidence.objects.filter(flight_log=flight_log).delete()

    documents = OperatorDocument.objects.none()
    if flight_log.created_by_id:
        documents = OperatorDocument.objects.filter(owner=flight_log.created_by)

    evidence = []
    for document_type in REQUIRED_DOCUMENT_TYPES:
        candidates = list(documents.filter(document_type=document_type))
        selected = _select_document_for_operation(candidates, operation_date)
        if selected is None:
            evidence.append(
                FlightDocumentEvidence(
                    flight_log=flight_log,
                    document_type=document_type,
                    title=_document_type_label(document_type),
                    status="missing",
                    required=True,
                    operation_date=operation_date,
                )
            )
            continue
        evidence.append(
            FlightDocumentEvidence(
                flight_log=flight_log,
                operator_document=selected,
                document_type=document_type,
                title=selected.title,
                identifier=selected.identifier,
                issuer=selected.issuer,
                issued_at=selected.issued_at,
                expires_at=selected.expires_at,
                file_sha256=selected.file_sha256,
                status=_document_status_at(selected, operation_date),
                required=True,
                operation_date=operation_date,
            )
        )
    return FlightDocumentEvidence.objects.bulk_create(evidence)


def generate_certificate(flight_log, check):
    data_sha = certificate_data_hash(flight_log, check)
    verification_url = certificate_verification_url(flight_log)
    pdf_bytes = _pdf_bytes(flight_log, check, data_sha, verification_url)
    filename = f"atestado-{flight_log.verification_id}.pdf"
    provider = get_signature_provider()
    try:
        signature = provider.sign_pdf(
            pdf_bytes,
            filename=filename,
            verification_id=flight_log.verification_id,
            data_sha256=data_sha,
        )
    except SignatureError as exc:
        pdf_sha = hashlib.sha256(pdf_bytes).hexdigest()
        cert, _ = Certificate.objects.update_or_create(
            flight_log=flight_log,
            defaults={
                "data_sha256": data_sha,
                "pdf_sha256": pdf_sha,
                "signature_provider": provider.code,
                "signature_protocol": "",
                "signature_status": "failed",
                "signature_metadata": {},
                "signature_error": str(exc),
                "signed_at": timezone.now(),
            },
        )
        cert.pdf.save(filename, ContentFile(pdf_bytes), save=True)
        raise

    pdf_sha = hashlib.sha256(signature.signed_pdf).hexdigest()
    cert, _ = Certificate.objects.update_or_create(
        flight_log=flight_log,
        defaults={
            "data_sha256": data_sha,
            "pdf_sha256": pdf_sha,
            "signature_provider": signature.provider,
            "signature_protocol": signature.protocol,
            "signature_status": "signed",
            "signature_metadata": signature.metadata,
            "signature_error": "",
            "signed_at": signature.signed_at,
        },
    )
    cert.pdf.save(filename, ContentFile(signature.signed_pdf), save=True)
    return cert


def certificate_verification_url(flight_log):
    return f"{settings.ATESTOAERO_PUBLIC_BASE_URL}/verify/{flight_log.verification_id}/"


def certificate_data_hash(flight_log, check=None):
    check = check or flight_log.compliance_check
    return _data_hash(flight_log, check)


def certificate_integrity(certificate):
    data_current = certificate_data_hash(certificate.flight_log)
    pdf_current = _file_sha256(certificate.pdf)
    return {
        "data_current_sha256": data_current,
        "pdf_current_sha256": pdf_current,
        "data_hash_ok": data_current == certificate.data_sha256,
        "pdf_hash_ok": pdf_current == certificate.pdf_sha256,
        "is_valid": data_current == certificate.data_sha256 and pdf_current == certificate.pdf_sha256,
    }


def geographic_evidence(flight_log):
    points = list(flight_log.telemetry_points.order_by("timestamp"))
    if not points:
        return {
            "point_count": 0,
            "started_at": None,
            "finished_at": None,
            "avg_speed_kmh": None,
            "bounds": {},
            "start": None,
            "end": None,
            "map_points": [],
        }

    speeds = [point.speed_kmh for point in points if point.speed_kmh is not None]
    map_points = [
        {
            "lat": float(point.latitude),
            "lon": float(point.longitude),
            "timestamp": timezone.localtime(point.timestamp).strftime("%d/%m/%Y %H:%M:%S"),
            "speed_kmh": float(point.speed_kmh) if point.speed_kmh is not None else None,
        }
        for point in points
    ]
    bounds = {
        "min_latitude": min(item["lat"] for item in map_points),
        "max_latitude": max(item["lat"] for item in map_points),
        "min_longitude": min(item["lon"] for item in map_points),
        "max_longitude": max(item["lon"] for item in map_points),
    }
    return {
        "point_count": len(points),
        "started_at": timezone.localtime(points[0].timestamp),
        "finished_at": timezone.localtime(points[-1].timestamp),
        "avg_speed_kmh": sum(speeds) / len(speeds) if speeds else None,
        "bounds": bounds,
        "start": map_points[0],
        "end": map_points[-1],
        "map_points": map_points,
    }


def operation_record_payload(flight_log):
    return {
        "portaria": "MAPA 298/2021",
        "article": "Art. 10",
        "started_at": flight_log.extracted_summary.get("started_at"),
        "finished_at": flight_log.extracted_summary.get("finished_at"),
        "coordinates_source": flight_log.extracted_summary.get("source_format"),
        "crop": flight_log.crop or flight_log.pesticide_label.crop,
        "treated_area_ha": flight_log.treated_area_ha,
        "activity_type": flight_log.activity_type,
        "activity_type_label": flight_log.get_activity_type_display() if flight_log.activity_type else "",
        "application_type": flight_log.application_type,
        "application_type_label": flight_log.get_application_type_display() if flight_log.application_type else "",
        "commercial_product": flight_log.pesticide_label.name,
        "product_class": flight_log.product_class,
        "product_class_label": flight_log.get_product_class_display() if flight_log.product_class else "",
        "active_ingredient": flight_log.pesticide_label.active_ingredient,
        "applied_volume_l": flight_log.applied_volume_l,
        "applied_dose": flight_log.applied_dose,
        "dose_unit": flight_log.dose_unit,
        "flight_height_m": flight_log.flight_height_m,
        "weather": {
            "temperature_c": flight_log.temperature_c,
            "relative_humidity_pct": flight_log.relative_humidity_pct,
            "wind_speed_kmh": flight_log.wind_speed_kmh,
            "wind_direction_deg": flight_log.wind_direction_deg,
        },
        "aircraft": {
            "model": flight_log.drone.model,
            "serial_number": flight_log.drone.serial_number,
            "anac_registration": flight_log.drone.anac_registration,
        },
        "nozzle_model": flight_log.nozzle_model,
    }


def _detect_delimiter(text):
    first = next((line for line in text.splitlines() if line.strip()), "")
    return max([",", ";", "\t"], key=lambda item: first.count(item))


def _map_headers(headers):
    normalized = {header.strip().lower().replace(" ", "_").replace("-", "_"): header for header in headers}
    mapped = {}
    for target, aliases in ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                mapped[target] = normalized[alias]
                break
    return mapped


def _parse_row(item, source_by_target):
    timestamp = dateparse.parse_datetime(item.get(source_by_target["timestamp"], "").strip())
    if timestamp is None:
        return None
    if timezone.is_naive(timestamp):
        timestamp = timezone.make_aware(timestamp, timezone.get_current_timezone())
    row = {
        "timestamp": timestamp,
        "latitude": _decimal(item.get(source_by_target["latitude"])),
        "longitude": _decimal(item.get(source_by_target["longitude"])),
    }
    if row["latitude"] is None or row["longitude"] is None:
        return None
    for field in ["altitude_m", "speed_kmh", "swath_width_m", "flow_l_min", "pressure_bar"]:
        row[field] = _decimal(item.get(source_by_target.get(field, ""), ""))
    return row


def _decimal(value):
    if value in [None, ""]:
        return None
    try:
        return Decimal(str(value).strip().replace(",", "."))
    except (InvalidOperation, ValueError):
        return None


def _range_rule(rules, suggestions, name, measured, minimum, maximum, unit, suggestion):
    measured = Decimal(measured)
    if measured < minimum or measured > maximum:
        severity = 2 if measured < minimum * Decimal("0.7") or measured > maximum * Decimal("1.2") else 1
        rules.append({"name": name, "status": "fail", "measured": str(measured), "expected": f"{minimum}-{maximum} {unit}", "severity": severity})
        suggestions.append(suggestion)
        return severity
    rules.append({"name": name, "status": "pass", "measured": str(measured), "expected": f"{minimum}-{maximum} {unit}", "severity": 0})
    return 0


def _max_rule(rules, suggestions, name, measured, maximum, unit, suggestion):
    measured = Decimal(measured)
    if measured > maximum:
        severity = 2 if measured > maximum * Decimal("1.1") else 1
        rules.append({"name": name, "status": "fail", "measured": str(measured), "expected": f"<= {maximum} {unit}", "severity": severity})
        suggestions.append(suggestion)
        return severity
    rules.append({"name": name, "status": "pass", "measured": str(measured), "expected": f"<= {maximum} {unit}", "severity": 0})
    return 0


def _min_rule(rules, suggestions, name, measured, minimum, unit, suggestion):
    measured = Decimal(measured)
    if measured < minimum:
        severity = 2 if measured < minimum * Decimal("0.8") else 1
        rules.append({"name": name, "status": "fail", "measured": str(measured), "expected": f">= {minimum} {unit}", "severity": severity})
        suggestions.append(suggestion)
        return severity
    rules.append({"name": name, "status": "pass", "measured": str(measured), "expected": f">= {minimum} {unit}", "severity": 0})
    return 0


def _data_hash(flight_log, check):
    document_evidence = list(flight_log.document_evidence.all())
    payload = {
        "verification_id": str(flight_log.verification_id),
        "original_sha256": flight_log.original_sha256,
        "drone": flight_log.drone.serial_number,
        "label": flight_log.pesticide_label.name,
        "farm": flight_log.farm_name,
        "operation_record": operation_record_payload(flight_log),
        "weather": {
            "wind": str(flight_log.wind_speed_kmh),
            "wind_direction_deg": flight_log.wind_direction_deg,
            "temperature": str(flight_log.temperature_c),
            "humidity": str(flight_log.relative_humidity_pct),
            "water_body_distance": flight_log.water_body_distance_m,
        },
        "summary": flight_log.extracted_summary,
        "compliance": check.evaluated_rules,
    }
    if document_evidence:
        payload["document_evidence"] = _document_evidence_payload(document_evidence)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _document_evidence_payload(evidence):
    return [
        {
            "document_type": item.document_type,
            "title": item.title,
            "identifier": item.identifier,
            "issuer": item.issuer,
            "issued_at": item.issued_at,
            "expires_at": item.expires_at,
            "file_sha256": item.file_sha256,
            "status": item.status,
            "required": item.required,
            "operation_date": item.operation_date,
            "captured_at": item.captured_at,
        }
        for item in evidence
    ]


def _flight_operation_date(flight_log):
    if flight_log.extracted_summary.get("timestamp_source") == "synthetic_sequence":
        return timezone.localtime(flight_log.created_at).date()
    started_at = flight_log.extracted_summary.get("started_at")
    parsed = dateparse.parse_datetime(started_at) if started_at else None
    if parsed is not None:
        if timezone.is_naive(parsed):
            parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
        return timezone.localtime(parsed).date()
    return timezone.localtime(flight_log.created_at).date()


def _select_document_for_operation(documents, operation_date):
    if not documents:
        return None

    priority = {"valid": 0, "expiring": 1, "unknown": 2, "expired": 3}

    def sort_key(document):
        status = _document_status_at(document, operation_date)
        expires_at = document.expires_at or date.max
        expired_distance = abs((expires_at - operation_date).days)
        return (priority[status], expired_distance, -document.pk)

    return sorted(documents, key=sort_key)[0]


def _document_status_at(document, operation_date):
    if not document.expires_at:
        return "unknown"
    days = (document.expires_at - operation_date).days
    if days < 0:
        return "expired"
    if days <= 30:
        return "expiring"
    return "valid"


def _document_type_label(document_type):
    return dict(OperatorDocument.TYPE_CHOICES).get(document_type, document_type)


def _file_sha256(file_field):
    hasher = hashlib.sha256()
    file_field.open("rb")
    try:
        for chunk in file_field.chunks():
            hasher.update(chunk)
    finally:
        file_field.close()
    return hasher.hexdigest()


def _pdf_bytes(flight_log, check, data_sha, verification_url):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title="Atestado Digital de Conformidade de Deriva",
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )
    styles = getSampleStyleSheet()
    qr = _qr_drawing(verification_url)
    geo = geographic_evidence(flight_log)
    document_evidence = list(flight_log.document_evidence.all())
    story = [
        Paragraph("AtestoAero - Atestado Digital de Conformidade de Deriva", styles["Title"]),
        Paragraph("Cartorio Digital da Deriva | Documento auditavel e verificavel por QR Code", styles["Normal"]),
        Spacer(1, 12),
        Table(
            [
                [
                    [
                        Paragraph(f"<b>ID de verificacao:</b> {flight_log.verification_id}", styles["Normal"]),
                        Paragraph(f"<b>URL publica:</b> {verification_url}", styles["Normal"]),
                        Paragraph(f"<b>Emitido em:</b> {timezone.localtime(timezone.now()).strftime('%d/%m/%Y %H:%M:%S')}", styles["Normal"]),
                    ],
                    qr,
                ]
            ],
            colWidths=[390, 100],
        ),
        Spacer(1, 12),
        Paragraph("Operacao", styles["Heading2"]),
        Table(
            [
                ["Operador", flight_log.operator_name],
                ["Fazenda", f"{flight_log.farm_name} / {flight_log.field_name}"],
                ["Drone", f"{flight_log.drone.model} - {flight_log.drone.serial_number}"],
                ["Identificacao ANAC", flight_log.drone.anac_registration or "-"],
                ["Cultura", flight_log.crop or flight_log.pesticide_label.crop],
                ["Area tratada", f"{flight_log.treated_area_ha} ha" if flight_log.treated_area_ha is not None else "-"],
                ["Tipo de atividade", flight_log.get_activity_type_display() if flight_log.activity_type else "-"],
                ["Tipo de aplicacao", flight_log.get_application_type_display() if flight_log.application_type else "-"],
                ["Produto", flight_log.pesticide_label.name],
                ["Classe do produto", flight_log.get_product_class_display() if flight_log.product_class else "-"],
                ["Volume / dose", f"{flight_log.applied_volume_l or '-'} L / {flight_log.applied_dose or '-'} {flight_log.dose_unit or ''}".strip()],
                ["Altura de voo", f"{flight_log.flight_height_m} m" if flight_log.flight_height_m is not None else "-"],
                ["Ponta/bico", flight_log.nozzle_model or "-"],
                ["Semaforo", check.status.upper()],
                ["Periodo do log", f"{flight_log.extracted_summary.get('started_at', '-')} ate {flight_log.extracted_summary.get('finished_at', '-')}"],
                ["Pontos de telemetria", str(flight_log.extracted_summary.get("point_count", "-"))],
            ],
            colWidths=[130, 360],
        ),
        Spacer(1, 12),
        Paragraph("Regras avaliadas", styles["Heading2"]),
        Table(
            [["Regra", "Medido", "Esperado", "Status"]]
            + [[rule["name"], rule.get("measured", "-"), rule.get("expected", "-"), rule["status"]] for rule in check.evaluated_rules],
            colWidths=[130, 110, 150, 90],
        ),
        Spacer(1, 12),
        Paragraph("Evidencia geografica", styles["Heading2"]),
        Table(
            [
                ["Temperatura", f"{flight_log.temperature_c} C"],
                ["Umidade relativa", f"{flight_log.relative_humidity_pct}%"],
                ["Vento", f"{flight_log.wind_speed_kmh} km/h"],
                ["Direcao do vento", f"{flight_log.wind_direction_deg} graus" if flight_log.wind_direction_deg is not None else "-"],
                ["Pontos processados", str(geo["point_count"])],
                ["Inicio", geo["started_at"].strftime("%d/%m/%Y %H:%M:%S") if geo["started_at"] else "-"],
                ["Fim", geo["finished_at"].strftime("%d/%m/%Y %H:%M:%S") if geo["finished_at"] else "-"],
                ["Velocidade media", f"{geo['avg_speed_kmh']:.2f} km/h" if geo["avg_speed_kmh"] is not None else "-"],
                ["Ponto inicial", f"{geo['start']['lat']}, {geo['start']['lon']}" if geo["start"] else "-"],
                ["Ponto final", f"{geo['end']['lat']}, {geo['end']['lon']}" if geo["end"] else "-"],
                ["Latitude min/max", f"{geo['bounds'].get('min_latitude', '-')} / {geo['bounds'].get('max_latitude', '-')}"],
                ["Longitude min/max", f"{geo['bounds'].get('min_longitude', '-')} / {geo['bounds'].get('max_longitude', '-')}"],
            ],
            colWidths=[130, 360],
        ),
        Spacer(1, 12),
        Paragraph("Regularidade documental", styles["Heading2"]),
        Table(
            [["Documento", "Status", "Vencimento", "Hash do anexo"]]
            + [
                [
                    item.get_document_type_display(),
                    item.get_status_display(),
                    item.expires_at.strftime("%d/%m/%Y") if item.expires_at else "-",
                    item.file_sha256[:16] if item.file_sha256 else "-",
                ]
                for item in document_evidence
            ]
            if document_evidence
            else [["Documento", "Status", "Vencimento", "Hash do anexo"], ["Evidencia documental", "Nao capturada", "-", "-"]],
            colWidths=[150, 110, 90, 140],
        ),
        Spacer(1, 12),
        Paragraph("Cadeia de custodia", styles["Heading2"]),
        Paragraph(f"Hash SHA-256 do log original: {flight_log.original_sha256}", styles["Code"]),
        Paragraph(f"Hash SHA-256 dos dados: {data_sha}", styles["Code"]),
        Paragraph("Assinatura digital: consultar protocolo e integridade no portal publico de verificacao.", styles["Normal"]),
    ]
    for element in story:
        if isinstance(element, Table):
            element.setStyle(
                TableStyle(
                    [
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
    doc.build(story)
    return buffer.getvalue()


def _qr_drawing(value):
    qr_code = QrCodeWidget(value)
    bounds = qr_code.getBounds()
    width = bounds[2] - bounds[0]
    height = bounds[3] - bounds[1]
    drawing = Drawing(92, 92, transform=[92 / width, 0, 0, 92 / height, 0, 0])
    drawing.add(qr_code)
    return drawing
