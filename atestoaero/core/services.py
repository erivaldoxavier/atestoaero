import csv
import hashlib
import io
import json
import re
import shlex
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone as dt_timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import dateparse, timezone
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .models import (
    AuditEvent,
    Certificate,
    ComplianceCheck,
    DriftRiskPrediction,
    FlightDocumentEvidence,
    FlightLog,
    OperatorDocument,
    TelemetryPoint,
    audit,
)
from .signatures import SignatureError, get_signature_provider


ICA_100_40_REFERENCE = {
    "code": "ICA 100-40",
    "title": "Aeronaves Nao Tripuladas e o Acesso ao Espaco Aereo Brasileiro",
    "authority": "DECEA",
    "effective_from": "2026-07-01",
    "source_url": "https://publicacoes.decea.mil.br/publicacao/ica-100-40",
}

REGULATORY_REFERENCES = {
    "mapa_298": {
        "code": "Portaria MAPA 298/2021",
        "title": "Operacao de aeronaves remotamente pilotadas destinadas a aplicacao agricola",
        "authority": "MAPA",
        "source_url": "https://www.in.gov.br/en/web/dou/-/portaria-mapa-n-298-de-22-de-setembro-de-2021-347039095",
    },
    "anac_rbac_e94": {
        "code": "RBAC-E 94",
        "title": "Regras gerais para aeronaves nao tripuladas de uso civil",
        "authority": "ANAC",
        "source_url": "https://www.gov.br/anac/pt-br/assuntos/drones",
    },
    "decea_ica_100_40": ICA_100_40_REFERENCE,
    "anatel_homologation": {
        "code": "Homologacao ANATEL",
        "title": "Homologacao de produtos de telecomunicacoes e radiocomunicacao",
        "authority": "ANATEL",
        "source_url": "https://www.gov.br/pt-br/servicos/homologar-produtos-de-telecomunicacoes-anatel",
    },
    "agrofit": {
        "code": "AGROFIT / Bula oficial",
        "title": "Cadastro e restricoes oficiais de defensivos agricolas",
        "authority": "MAPA / ANVISA / IBAMA",
        "source_url": "https://agrofit.agricultura.gov.br/agrofit_cons/principal_agrofit_cons",
    },
    "icp_brasil": {
        "code": "PAdES / ICP-Brasil",
        "title": "Assinatura digital e carimbo de evidencias do PDF",
        "authority": "ITI / Autoridade Certificadora",
        "source_url": "https://www.gov.br/iti/pt-br",
    },
    "lgpd": {
        "code": "LGPD",
        "title": "Minimizacao, finalidade e trilha de tratamento de dados operacionais",
        "authority": "ANPD",
        "source_url": "https://www.gov.br/anpd/pt-br",
    },
}


ALIASES = {
    "timestamp": [
        "timestamp",
        "time",
        "datetime",
        "date_time",
        "data_hora",
        "datahora",
        "gps_time",
        "record_time",
        "operation_time",
        "sample_time",
        "created_at",
        "utc_time",
    ],
    "latitude": [
        "latitude",
        "lat",
        "gps_latitude",
        "gps_lat",
        "position_latitude",
        "position_lat",
        "wgs84_latitude",
        "wgs84_lat",
    ],
    "longitude": [
        "longitude",
        "lon",
        "lng",
        "gps_longitude",
        "gps_lon",
        "gps_lng",
        "position_longitude",
        "position_lon",
        "position_lng",
        "wgs84_longitude",
        "wgs84_lon",
    ],
    "altitude_m": [
        "altitude_m",
        "altitude",
        "height",
        "height_m",
        "relative_height",
        "relative_height_m",
        "flight_height",
        "flight_height_m",
        "agl_m",
    ],
    "speed_kmh": [
        "speed_kmh",
        "speed",
        "velocidade",
        "velocity",
        "ground_speed",
        "ground_speed_kmh",
        "horizontal_speed",
        "horizontal_speed_kmh",
        "speed_m_s",
        "speed_ms",
        "velocity_m_s",
        "velocity_ms",
        "ground_speed_m_s",
        "ground_speed_ms",
    ],
    "swath_width_m": [
        "swath_width_m",
        "swath_width",
        "swath",
        "largura_faixa",
        "largura_de_faixa",
        "spray_width",
        "spray_width_m",
        "operation_width",
        "operation_width_m",
        "route_width",
        "route_width_m",
    ],
    "flow_l_min": [
        "flow_l_min",
        "flow",
        "vazao",
        "vazao_l_min",
        "rate",
        "flow_rate",
        "flow_rate_l_min",
        "spray_flow",
        "spray_flow_l_min",
        "liquid_flow",
        "liquid_flow_l_min",
    ],
    "pressure_bar": [
        "pressure_bar",
        "pressure",
        "pressao",
        "spray_pressure",
        "spray_pressure_bar",
        "liquid_pressure",
        "liquid_pressure_bar",
        "pressure_kpa",
        "spray_pressure_kpa",
    ],
}

CANONICAL_TELEMETRY_FIELDS = [
    "timestamp",
    "latitude",
    "longitude",
    "altitude_m",
    "speed_kmh",
    "swath_width_m",
    "flow_l_min",
    "pressure_bar",
]

DATA_HASH_SCHEMA_VERSION = "v3"
DRIFT_RISK_MODEL_VERSION = "atestoaero-risk-v1"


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
        risk_prediction = predict_drift_risk(flight_log, check=check, document_evidence=document_evidence)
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
                "regulatory_matrix": regulatory_compliance_matrix(
                    flight_log,
                    document_evidence=document_evidence,
                    geo=geographic_evidence(flight_log),
                    certificate=cert,
                ),
                "compliance": check.status,
                "drift_risk": drift_risk_payload(risk_prediction),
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
    missing_optional_fields = [
        field
        for field in CANONICAL_TELEMETRY_FIELDS[3:]
        if all(row.get(field) is None for row in rows)
    ]
    return {
        "ingestion_contract_version": "2026-06-25",
        "source_format": source_format,
        "parser": "atestoaero-canonical-telemetry",
        "canonical_fields": CANONICAL_TELEMETRY_FIELDS,
        "missing_optional_fields": missing_optional_fields,
        "coordinate_reference_system": "WGS84",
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


def predict_drift_risk(flight_log, *, check=None, document_evidence=None, geo=None):
    check = check or getattr(flight_log, "compliance_check", None)
    document_evidence = list(document_evidence) if document_evidence is not None else list(flight_log.document_evidence.all())
    geo = geo or geographic_evidence(flight_log)
    label = flight_log.pesticide_label

    factors = []
    recommendations = []
    score = 8

    def add_factor(name, status, points, measured, expected, explanation, recommendation=""):
        nonlocal score
        score += points
        factors.append(
            {
                "name": name,
                "status": status,
                "points": points,
                "measured": measured,
                "expected": expected,
                "explanation": explanation,
            }
        )
        if points > 0 and recommendation and recommendation not in recommendations:
            recommendations.append(recommendation)

    conformity_points = {"green": 0, "yellow": 18, "red": 35, "pending": 12}.get(flight_log.conformity_status, 12)
    add_factor(
        "Semáforo de conformidade",
        flight_log.conformity_status,
        conformity_points,
        flight_log.get_conformity_status_display(),
        "Verde preferencial",
        "Resultado consolidado das regras de bula cadastradas.",
        "Revisar operação e justificativa técnica quando o semáforo não estiver verde.",
    )

    wind = _decimal_value(flight_log.wind_speed_kmh)
    min_wind = _decimal_value(label.min_wind_speed_kmh)
    max_wind = _decimal_value(label.max_wind_speed_kmh)
    if wind is not None and min_wind is not None and max_wind is not None:
        if wind > max_wind:
            add_factor("Vento acima da bula", "critical", 24, f"{wind} km/h", f"<= {max_wind} km/h", "Vento acima do limite aumenta a probabilidade de deriva.", "Reprogramar a aplicação para janela de vento dentro da bula.")
        elif wind < min_wind:
            add_factor("Vento abaixo da faixa operacional", "attention", 10, f"{wind} km/h", f">= {min_wind} km/h", "Vento muito baixo pode favorecer inversão térmica e deposição irregular.", "Evitar aplicação em calmaria; validar estabilidade atmosférica.")
        elif max_wind and wind >= max_wind * Decimal("0.85"):
            add_factor("Vento próximo ao limite", "attention", 9, f"{wind} km/h", f"< {max_wind} km/h", "A operação está dentro da bula, mas próxima do limite superior.", "Monitorar vento em tempo real e reduzir velocidade/altura se necessário.")
        else:
            add_factor("Vento em faixa adequada", "ok", 0, f"{wind} km/h", f"{min_wind} a {max_wind} km/h", "Vento compatível com a janela operacional cadastrada.")

    temperature = _decimal_value(flight_log.temperature_c)
    max_temperature = _decimal_value(label.max_temperature_c)
    if temperature is not None and max_temperature is not None:
        if temperature > max_temperature:
            add_factor("Temperatura acima da bula", "critical", 18, f"{temperature} C", f"<= {max_temperature} C", "Temperatura elevada aumenta evaporação de gotas.", "Aplicar em horário de menor temperatura.")
        elif temperature >= max_temperature * Decimal("0.9"):
            add_factor("Temperatura próxima ao limite", "attention", 7, f"{temperature} C", f"< {max_temperature} C", "Temperatura ainda aceitável, mas com margem reduzida.", "Priorizar início da manhã ou fim da tarde.")
        else:
            add_factor("Temperatura adequada", "ok", 0, f"{temperature} C", f"<= {max_temperature} C", "Temperatura dentro do limite cadastrado.")

    humidity = _decimal_value(flight_log.relative_humidity_pct)
    min_humidity = _decimal_value(label.min_relative_humidity_pct)
    if humidity is not None and min_humidity is not None:
        if humidity < min_humidity:
            add_factor("Umidade abaixo da bula", "critical", 18, f"{humidity}%", f">= {min_humidity}%", "Baixa umidade eleva evaporação e deriva de gotas finas.", "Aguardar recuperação da umidade relativa.")
        elif humidity <= min_humidity + Decimal("8"):
            add_factor("Umidade com pouca margem", "attention", 6, f"{humidity}%", f"> {min_humidity}%", "Umidade dentro da regra, mas próxima do mínimo.", "Monitorar UR durante toda a aplicação.")
        else:
            add_factor("Umidade adequada", "ok", 0, f"{humidity}%", f">= {min_humidity}%", "Umidade compatível com boa deposição.")

    water_distance = _decimal_value(flight_log.water_body_distance_m)
    water_buffer = _decimal_value(label.water_body_buffer_m)
    if water_distance is not None and water_buffer is not None:
        if water_distance < water_buffer:
            add_factor("Distância de corpo d'água insuficiente", "critical", 20, f"{water_distance} m", f">= {water_buffer} m", "A operação cruza a faixa de segurança cadastrada.", "Revisar polígono, zona de exclusão e faixa de segurança.")
        elif water_distance <= water_buffer * Decimal("1.2"):
            add_factor("Distância ambiental com pouca margem", "attention", 8, f"{water_distance} m", f"> {water_buffer} m", "Há baixa margem em relação à distância mínima cadastrada.", "Registrar justificativa e reforçar buffer no mapa operacional.")
        else:
            add_factor("Distância ambiental adequada", "ok", 0, f"{water_distance} m", f">= {water_buffer} m", "Distância de corpo d'água acima do mínimo cadastrado.")

    height = _decimal_value(flight_log.flight_height_m)
    if height is None:
        add_factor("Altura de voo não informada", "attention", 8, "-", "Altura operacional registrada", "Campo obrigatório para rastreabilidade e estimativa de deriva.", "Informar altura real de voo na operação.")
    elif height > Decimal("5.0"):
        add_factor("Altura de voo elevada", "attention", 10, f"{height} m", "<= 5,0 m", "Altura maior amplia deslocamento lateral das gotas.", "Reduzir altura respeitando segurança e recomendação do equipamento.")
    elif height < Decimal("2.0"):
        add_factor("Altura de voo baixa", "attention", 4, f"{height} m", "2,0 a 5,0 m", "Altura muito baixa pode comprometer uniformidade de faixa.", "Validar sobreposição, faixa e segurança operacional.")
    else:
        add_factor("Altura de voo adequada", "ok", 0, f"{height} m", "2,0 a 5,0 m", "Altura compatível com aplicação de baixa deriva no MVP.")

    avg_speed = _decimal_value(geo.get("avg_speed_kmh"))
    if avg_speed is None:
        add_factor("Velocidade média ausente", "attention", 6, "-", "Velocidade registrada", "Telemetria sem velocidade reduz a precisão preditiva.", "Preferir exportação CSV/API com velocidade por ponto.")
    elif avg_speed > Decimal("28"):
        add_factor("Velocidade média elevada", "attention", 8, f"{avg_speed:.2f} km/h", "<= 28 km/h", "Velocidade elevada pode reduzir cobertura e aumentar arraste.", "Ajustar velocidade de aplicação para a faixa recomendada.")
    else:
        add_factor("Velocidade média operacional", "ok", 0, f"{avg_speed:.2f} km/h", "<= 28 km/h", "Velocidade média sem alerta nesta versão do modelo.")

    missing_fields = flight_log.extracted_summary.get("missing_optional_fields", [])
    if missing_fields:
        add_factor("Telemetria incompleta", "attention", min(10, len(missing_fields) * 3), ", ".join(missing_fields), "Campos canônicos completos", "Campos ausentes reduzem a confiança estatística da predição.", "Usar exportação estruturada DJI SmartFarm/AGMS ou decoder homologado.")
    else:
        add_factor("Telemetria completa", "ok", 0, "Campos canônicos presentes", "Campos canônicos completos", "Base de dados adequada para cálculo preditivo.")

    dose = _decimal_value(flight_log.applied_dose)
    dose_min = _decimal_value(label.dose_min)
    dose_max = _decimal_value(label.dose_max)
    if dose is None:
        add_factor("Dose não informada", "attention", 6, "-", "Dose registrada", "Dose é essencial para dossiê e análise operacional.", "Registrar dose aplicada em unidade compatível com a bula.")
    elif dose_min is not None and dose < dose_min:
        add_factor("Dose abaixo da faixa cadastrada", "attention", 6, f"{dose} {flight_log.dose_unit}", f">= {dose_min} {label.dose_unit}", "Dose fora da referência de bula exige revisão técnica.", "Conferir dose e alvo biológico da aplicação.")
    elif dose_max is not None and dose > dose_max:
        add_factor("Dose acima da faixa cadastrada", "attention", 8, f"{dose} {flight_log.dose_unit}", f"<= {dose_max} {label.dose_unit}", "Dose acima da bula aumenta necessidade de justificativa e auditoria.", "Revisar cadastro da bula e receita agronômica.")
    else:
        add_factor("Dose compatível", "ok", 0, f"{dose} {flight_log.dose_unit}", _dose_expected_label(label), "Dose registrada compatível com a faixa cadastrada.")

    invalid_docs = [item for item in document_evidence if item.status in ["expired", "missing"]]
    warning_docs = [item for item in document_evidence if item.status in ["expiring", "unknown"]]
    if invalid_docs:
        add_factor("Documentos críticos", "critical", min(14, len(invalid_docs) * 5), str(len(invalid_docs)), "0 vencidos/ausentes", "Documentos críticos não elevam deriva física, mas elevam risco regulatório da operação.", "Regularizar documentos antes de apresentação institucional.")
    elif warning_docs:
        add_factor("Documentos com ressalva", "attention", min(8, len(warning_docs) * 3), str(len(warning_docs)), "0 ressalvas", "Há evidências documentais com vencimento próximo ou sem vencimento.", "Atualizar anexos e vencimentos antes da reunião.")
    else:
        add_factor("Documentação regular", "ok", 0, "Sem bloqueios", "Documentos válidos", "Regularidade documental congelada no dossiê.")

    if label.manual_review_status != "approved":
        add_factor("Bula ainda não aprovada para piloto", "attention", 5, label.get_manual_review_status_display(), "Aprovado para piloto", "Fonte técnica precisa de revisão manual antes de uso jurídico.", "Conferir bula oficial no AGROFIT/MAPA e registrar hash da fonte.")
    else:
        add_factor("Bula aprovada para piloto", "ok", 0, label.get_manual_review_status_display(), "Aprovado para piloto", "Fonte técnica revisada para demonstração.")

    score = max(0, min(100, int(score)))
    level, label_text = _risk_level(score)
    probability = Decimal(str(min(95, max(3, round(score * 0.88 + 4, 2)))))
    if not recommendations:
        recommendations.append("Manter registro meteorológico, telemetria completa e evidências documentais atualizadas.")
    summary = (
        f"Score {score}/100 ({label_text}). Probabilidade operacional estimada de deriva/regulatório: "
        f"{probability}%. Modelo explicável baseado em telemetria, clima, bula, dose, altura, documentos e geografia."
    )
    feature_payload = {
        "model_type": "explainable_weighted_risk_mvp",
        "model_version": DRIFT_RISK_MODEL_VERSION,
        "conformity_status": flight_log.conformity_status,
        "wind_speed_kmh": str(flight_log.wind_speed_kmh),
        "temperature_c": str(flight_log.temperature_c),
        "relative_humidity_pct": str(flight_log.relative_humidity_pct),
        "water_body_distance_m": flight_log.water_body_distance_m,
        "flight_height_m": str(flight_log.flight_height_m) if flight_log.flight_height_m is not None else None,
        "avg_speed_kmh": str(avg_speed) if avg_speed is not None else None,
        "missing_optional_fields": missing_fields,
        "document_statuses": [item.status for item in document_evidence],
        "pesticide_manual_review_status": label.manual_review_status,
    }
    prediction, _ = DriftRiskPrediction.objects.update_or_create(
        flight_log=flight_log,
        defaults={
            "score": score,
            "probability_pct": probability,
            "level": level,
            "label": label_text,
            "model_version": DRIFT_RISK_MODEL_VERSION,
            "summary": summary,
            "factors": factors,
            "recommendations": recommendations,
            "feature_payload": feature_payload,
        },
    )
    return prediction


def drift_risk_payload(prediction):
    if not prediction:
        return None
    return {
        "score": prediction.score,
        "probability_pct": prediction.probability_pct,
        "level": prediction.level,
        "level_label": prediction.get_level_display(),
        "label": prediction.label,
        "model_version": prediction.model_version,
        "summary": prediction.summary,
        "factors": prediction.factors,
        "recommendations": prediction.recommendations,
        "feature_payload": prediction.feature_payload,
        "created_at": prediction.created_at,
        "updated_at": prediction.updated_at,
    }


def _risk_level(score):
    if score >= 75:
        return "critical", "Risco crítico"
    if score >= 50:
        return "high", "Risco alto"
    if score >= 25:
        return "moderate", "Risco moderado"
    return "low", "Risco baixo"


def _dose_expected_label(label):
    if label.dose_min is None and label.dose_max is None:
        return "Dose registrada"
    if label.dose_min == label.dose_max or label.dose_max is None:
        return f"{label.dose_min} {label.dose_unit}".strip()
    if label.dose_min is None:
        return f"até {label.dose_max} {label.dose_unit}".strip()
    return f"{label.dose_min} a {label.dose_max} {label.dose_unit}".strip()


def _decimal_value(value):
    if value in [None, ""]:
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None


REQUIRED_DOCUMENT_TYPES = [
    "cafir",
    "insurance",
    "anac_license",
    "drone_registration",
    "sipeagro_registration",
    "sarpas_authorization",
    "anatel_homologation",
    "operator_certificate",
    "technical_responsibility",
]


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
    data_payload = certificate_data_hash_payload(flight_log, check)
    data_sha = _hash_payload(data_payload)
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
                "data_schema_version": DATA_HASH_SCHEMA_VERSION,
                "data_payload": data_payload,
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
            "data_schema_version": DATA_HASH_SCHEMA_VERSION,
            "data_payload": data_payload,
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


def certificate_verification_url(flight_log, base_url=None):
    public_base_url = (base_url or settings.ATESTOAERO_PUBLIC_BASE_URL).rstrip("/")
    return f"{public_base_url}/verify/{flight_log.verification_id}/"


def certificate_data_hash(flight_log, check=None):
    return _hash_payload(certificate_data_hash_payload(flight_log, check))


def certificate_data_hash_payload(flight_log, check=None):
    check = check or flight_log.compliance_check
    return _json_safe_payload(_data_hash_payload(flight_log, check, schema_version=DATA_HASH_SCHEMA_VERSION))


def certificate_integrity(certificate):
    check = certificate.flight_log.compliance_check
    data_payload_current = _hash_payload(certificate.data_payload) if certificate.data_payload else ""
    data_current = _data_hash(certificate.flight_log, check, schema_version="v2")
    legacy_data_current = _data_hash(certificate.flight_log, check, schema_version="v1")
    data_payload_ok = bool(certificate.data_payload) and data_payload_current == certificate.data_sha256
    data_hash_ok = data_current == certificate.data_sha256
    legacy_data_hash_ok = legacy_data_current == certificate.data_sha256
    pdf_current = _file_sha256(certificate.pdf)
    return {
        "data_payload_sha256": data_payload_current,
        "data_current_sha256": data_current,
        "data_legacy_sha256": legacy_data_current,
        "pdf_current_sha256": pdf_current,
        "data_hash_ok": data_payload_ok or data_hash_ok or legacy_data_hash_ok,
        "data_hash_schema": (
            f"{certificate.data_schema_version}-snapshot"
            if data_payload_ok
            else ("v2" if data_hash_ok else ("v1" if legacy_data_hash_ok else "mismatch"))
        ),
        "pdf_hash_ok": pdf_current == certificate.pdf_sha256,
        "is_valid": (data_payload_ok or data_hash_ok or legacy_data_hash_ok) and pdf_current == certificate.pdf_sha256,
    }


def institutional_dossier_pdf_bytes(flight_log, verification_url=None):
    from .regulatory import REGULATORY_SCHEMA_VERSION, validate_audit_chain

    certificate = getattr(flight_log, "certificate", None)
    check = getattr(flight_log, "compliance_check", None)
    integrity = certificate_integrity(certificate) if certificate else None
    geo = geographic_evidence(flight_log)
    document_evidence = list(flight_log.document_evidence.all())
    audit_events = list(AuditEvent.objects.filter(object_type="FlightLog", object_id=str(flight_log.pk)).order_by("created_at", "id"))
    audit_chain = validate_audit_chain()
    verification_url = verification_url or certificate_verification_url(flight_log)
    aviation_compliance = aviation_compliance_ica_100_40(flight_log, document_evidence=document_evidence, geo=geo)
    regulatory_matrix = regulatory_compliance_matrix(
        flight_log,
        document_evidence=document_evidence,
        geo=geo,
        certificate=certificate,
    )
    drift_risk = getattr(flight_log, "drift_risk", None)

    document_totals = _document_evidence_totals(document_evidence)
    dossier_label = _dossier_label(flight_log, integrity, document_totals)
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title="Dossie Regulatorio do Voo AtestoAero",
        author="AtestoAero",
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=17 * mm,
        bottomMargin=16 * mm,
    )
    styles = _pdf_styles()
    story = [
        _dossier_cover_table(flight_log, verification_url, dossier_label, styles),
        Spacer(1, 14),
        Paragraph(
            "Este relatório consolida evidências operacionais, documentais, geográficas, aeronáuticas e "
            "criptográficas para apresentação técnica a operadores, entidades setoriais e órgãos reguladores. "
            "O atestado digital assinado permanece como documento principal de verificação pública.",
            styles["Body"],
        ),
        Spacer(1, 12),
        _section_title("Síntese Executiva", styles),
        _styled_table(
            [
                ["Status do dossiê", dossier_label],
                ["Conformidade de deriva", flight_log.get_conformity_status_display()],
                ["Matriz regulatória", regulatory_matrix["label"]],
                ["IA preditiva de deriva", _drift_risk_label(drift_risk)],
                ["Conformidade aeronáutica", aviation_compliance["label"]],
                ["Integridade do atestado", _integrity_label(integrity)],
                ["Assinatura PAdES", _signature_label(certificate)],
                ["Cadeia de auditoria", f"{audit_chain['checked']} eventos verificados"],
                ["Consulta pública", verification_url],
            ],
            [125, 350],
            styles,
        ),
        Spacer(1, 10),
        _section_title("Operação Registrada", styles),
        _styled_table(
            [
                ["Operador", flight_log.operator_name],
                ["Fazenda / talhão", f"{flight_log.farm_name} / {flight_log.field_name or '-'}"],
                ["Cultura e área", f"{flight_log.crop or flight_log.pesticide_label.crop} / {_value_or_dash(flight_log.treated_area_ha)} ha"],
                ["Atividade / aplicação", f"{flight_log.get_activity_type_display() or '-'} / {flight_log.get_application_type_display() or '-'}"],
                ["Produto comercial", flight_log.pesticide_label.name],
                ["Registro MAPA", flight_log.pesticide_label.registration_number or "-"],
                ["Classe / ingrediente ativo", f"{flight_log.get_product_class_display() or '-'} / {flight_log.pesticide_label.active_ingredient or '-'}"],
                ["Volume / dose", f"{_value_or_dash(flight_log.applied_volume_l)} L / {_value_or_dash(flight_log.applied_dose)} {flight_log.dose_unit or ''}".strip()],
                ["Drone", f"{flight_log.drone.model} - série {flight_log.drone.serial_number}"],
                ["Registro ANAC", flight_log.drone.anac_registration or "-"],
                ["Altura de voo", f"{_value_or_dash(flight_log.flight_height_m)} m"],
                ["Ponta/bico", flight_log.nozzle_model or "-"],
            ],
            [125, 350],
            styles,
        ),
        Spacer(1, 10),
        _section_title("Rastreabilidade MAPA 298/2021", styles),
        _styled_table(
            [
                ["Data/hora início e fim", _period_label(geo)],
                ["Coordenadas geográficas", _coordinates_label(geo)],
                ["Dados meteorológicos", _weather_label(flight_log)],
                ["Distância de corpo d'água", f"{flight_log.water_body_distance_m} m"],
                ["Fonte da bula", _label_source_label(flight_log.pesticide_label)],
                ["Revisão da bula", flight_log.pesticide_label.get_manual_review_status_display()],
                ["Fonte DJI/telemetria", flight_log.extracted_summary.get("source_format", "-")],
            ],
            [125, 350],
            styles,
        ),
        Spacer(1, 10),
        _section_title("Matriz Regulatória Oficial", styles),
        Paragraph(
            "Leitura executiva das normas e evidências associadas ao voo. O status indica a evidência registrada "
            "no AtestoAero e os pontos que exigem documento externo ou validação manual pelo operador.",
            styles["Body"],
        ),
        Spacer(1, 6),
        _regulatory_matrix_table(regulatory_matrix, styles),
        Spacer(1, 10),
        _section_title("AtestoAero AI Risk - Predição de Deriva", styles),
        Paragraph(
            "Score explicável do MVP para estimar risco operacional e regulatório de deriva com base em clima, "
            "telemetria, bula, dose, altura de voo, evidências documentais e distância ambiental.",
            styles["Body"],
        ),
        Spacer(1, 6),
        _drift_risk_table(drift_risk, styles),
        Spacer(1, 10),
        _section_title("Conformidade Aeronáutica - ICA 100-40/2026", styles),
        Paragraph(
            "Quadro de evidências para o acesso seguro ao Espaço Aéreo Brasileiro por aeronaves não tripuladas. "
            "Itens sem integração automática, como autorização operacional/SARPAS, ficam marcados para validação manual.",
            styles["Body"],
        ),
        Spacer(1, 6),
        _styled_table(
            [
                ["Norma", f"{aviation_compliance['reference']['code']} - {aviation_compliance['reference']['authority']}"],
                ["Vigência", aviation_compliance["reference"]["effective_from"]],
                ["Fonte oficial", aviation_compliance["reference"]["source_url"]],
                ["Status ICA 100-40", aviation_compliance["label"]],
            ],
            [125, 350],
            styles,
        ),
        Spacer(1, 6),
        _aviation_compliance_table(aviation_compliance, styles),
        PageBreak(),
        _section_title("Evidência Geográfica", styles),
        _styled_table(
            [
                ["Pontos processados", str(geo["point_count"])],
                ["Início", _datetime_label(geo["started_at"])],
                ["Fim", _datetime_label(geo["finished_at"])],
                ["Velocidade média", f"{geo['avg_speed_kmh']:.2f} km/h" if geo["avg_speed_kmh"] is not None else "-"],
                ["Ponto inicial", _point_label(geo["start"])],
                ["Ponto final", _point_label(geo["end"])],
                ["Bounding box", _bounds_label(geo["bounds"])],
            ],
            [125, 350],
            styles,
        ),
        Spacer(1, 10),
        _section_title("Regras de Conformidade", styles),
        _compliance_table(check, styles),
        Spacer(1, 10),
        _section_title("Regularidade Documental", styles),
        Paragraph(
            f"{document_totals['valid']} válidos, {document_totals['expiring']} vencem em breve, "
            f"{document_totals['expired']} vencidos, {document_totals['missing']} ausentes e "
            f"{document_totals['unknown']} sem vencimento informado.",
            styles["Body"],
        ),
        Spacer(1, 6),
        _document_table(document_evidence, styles),
        PageBreak(),
        _section_title("Hashes e Assinatura", styles),
        _styled_table(
            [
                ["Código de verificação", str(flight_log.verification_id)],
                ["Hash do log original", flight_log.original_sha256 or "pendente"],
                ["Hash dos dados canônicos", certificate.data_sha256 if certificate else "pendente"],
                ["Hash do PDF assinado", certificate.pdf_sha256 if certificate else "pendente"],
                ["Assinatura ICP-Brasil/PAdES", _signature_label(certificate)],
                ["Ambiente de assinatura", _signature_environment_label(certificate)],
                ["Protocolo Bry", _signature_operation_id(certificate)],
                ["Hash Bry do documento", _signature_operation_document_hash(certificate)],
                ["Documento assinado", _signature_operation_document_name(certificate)],
                ["Modo de resposta", _signature_response_mode(certificate)],
                ["Validação de integridade", _integrity_label(integrity)],
            ],
            [125, 350],
            styles,
        ),
        Spacer(1, 6),
        Paragraph(_signature_note(certificate), styles["Small"]),
        Spacer(1, 10),
        _section_title("Trilha de Auditoria", styles),
        _styled_table(
            [
                ["Schema regulatório", REGULATORY_SCHEMA_VERSION],
                ["Eventos na cadeia", str(audit_chain["checked"])],
                ["Cadeia íntegra", "Sim" if audit_chain["is_valid"] else "Não"],
                ["Último hash", audit_chain["last_hash"] or "-"],
            ],
            [125, 350],
            styles,
        ),
        Spacer(1, 8),
        _audit_table(audit_events, styles),
        Spacer(1, 12),
        Paragraph(
            "Nota: a versão atual do MVP demonstra a cadeia de custódia, consulta pública, armazenamento versionado "
            "e adaptador de assinatura. A homologação final com provedor ICP-Brasil e fontes oficiais de bula deve "
            "ser executada antes de uso jurídico em produção.",
            styles["Small"],
        ),
    ]
    doc.build(story, onFirstPage=_pdf_footer, onLaterPages=_pdf_footer)
    return buffer.getvalue()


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


def aviation_compliance_ica_100_40(flight_log, *, document_evidence=None, geo=None):
    document_evidence = list(document_evidence) if document_evidence is not None else list(flight_log.document_evidence.all())
    geo = geo or geographic_evidence(flight_log)
    items = [
        _aviation_item(
            "Identificação da aeronave",
            "Registro ANAC vinculado ao drone usado na operação.",
            "ok" if flight_log.drone.anac_registration else "attention",
            flight_log.drone.anac_registration or "Registro ANAC não informado no cadastro do drone.",
            required=True,
        ),
        _document_aviation_item(
            document_evidence,
            "anac_license",
            "Habilitação/licença do operador",
            "Documento do operador usado como evidência de regularidade aeronáutica.",
        ),
        _document_aviation_item(
            document_evidence,
            "drone_registration",
            "Documento de registro da aeronave",
            "Anexo documental do registro da aeronave usado no voo.",
        ),
        _aviation_item(
            "Rastreabilidade temporal e geográfica",
            "Período do voo, coordenadas de início/fim e trilha registrada.",
            "ok" if geo.get("point_count") and geo.get("started_at") and geo.get("finished_at") else "attention",
            _period_label(geo) if geo.get("point_count") else "Telemetria geográfica insuficiente.",
            required=True,
        ),
        _aviation_item(
            "Perfil operacional registrado",
            "Altura de voo, aeronave, operador e finalidade agrícola preservados no dossiê.",
            "ok" if flight_log.flight_height_m else "attention",
            f"Altura: {_value_or_dash(flight_log.flight_height_m)} m; atividade: {flight_log.get_activity_type_display() or '-'}",
            required=True,
        ),
        _manual_authorization_item(document_evidence),
    ]

    statuses = [item["status"] for item in items]
    if any(status in {"expired", "missing"} for status in statuses):
        overall_status = "requires_attention"
        label = "Requer regularização"
    elif any(status in {"attention", "manual_required", "expiring", "unknown"} for status in statuses):
        overall_status = "attention"
        label = "Com validação manual"
    else:
        overall_status = "ready"
        label = "Evidências registradas"

    return {
        "reference": ICA_100_40_REFERENCE,
        "overall_status": overall_status,
        "label": label,
        "items": items,
        "disclaimer": (
            "O AtestoAero registra evidências aeronáuticas e documentais. A autorização operacional de acesso "
            "ao espaço aéreo deve ser validada pelo operador junto aos sistemas e regras aplicáveis do DECEA."
        ),
    }


def regulatory_compliance_matrix(flight_log, *, document_evidence=None, geo=None, certificate=None):
    document_evidence = list(document_evidence) if document_evidence is not None else list(flight_log.document_evidence.all())
    geo = geo or geographic_evidence(flight_log)
    certificate = certificate if certificate is not None else getattr(flight_log, "certificate", None)
    label = flight_log.pesticide_label
    audit_count = AuditEvent.objects.filter(object_type="FlightLog", object_id=str(flight_log.pk)).count()

    sections = [
        _regulatory_section(
            "mapa_298",
            "MAPA - Portaria 298/2021",
            REGULATORY_REFERENCES["mapa_298"],
            [
                _regulatory_item(
                    "Registro completo da operação",
                    "Data/hora, coordenadas, cultura, área, tipo de aplicação, produto, dose, altura, clima, ARP e bico.",
                    "ok" if _mapa_operation_record_complete(flight_log, geo) else "attention",
                    "Campos essenciais capturados no upload e no processamento." if _mapa_operation_record_complete(flight_log, geo) else "Há campos operacionais pendentes no registro do voo.",
                    action="Conferir formulário de upload e telemetria antes da emissão definitiva.",
                ),
                _document_regulatory_item(
                    document_evidence,
                    "sipeagro_registration",
                    "Registro MAPA/SIPEAGRO do operador",
                    "Evidência documental de regularidade do prestador para aplicação agrícola.",
                    action="Cadastrar o comprovante MAPA/SIPEAGRO do operador ou empresa.",
                ),
                _document_regulatory_item(
                    document_evidence,
                    "operator_certificate",
                    "Capacitação/certificado do aplicador",
                    "Evidência de capacitação aplicável à operação agrícola com ARP.",
                    action="Anexar certificado de curso/capacitação exigível ao operador.",
                ),
                _document_regulatory_item(
                    document_evidence,
                    "technical_responsibility",
                    "Responsabilidade técnica",
                    "Evidência de responsável técnico quando aplicável ao piloto ou contrato.",
                    action="Anexar ART, TRT, receituário ou documento técnico correspondente quando aplicável.",
                ),
            ],
        ),
        _regulatory_section(
            "anac",
            "ANAC - RBAC-E 94",
            REGULATORY_REFERENCES["anac_rbac_e94"],
            [
                _regulatory_item(
                    "Identificação ANAC da aeronave",
                    "Registro aeronáutico informado no cadastro do drone usado no voo.",
                    "ok" if flight_log.drone.anac_registration else "missing",
                    flight_log.drone.anac_registration or "Registro ANAC não informado.",
                    action="Cadastrar identificação/registro ANAC do equipamento.",
                ),
                _document_regulatory_item(
                    document_evidence,
                    "anac_license",
                    "Habilitação/licença do operador",
                    "Documento do operador usado como evidência de regularidade aeronáutica.",
                    action="Cadastrar licença, habilitação ou comprovante operacional do piloto.",
                ),
                _document_regulatory_item(
                    document_evidence,
                    "drone_registration",
                    "Registro documental do drone",
                    "Anexo que comprova vínculo do equipamento usado na operação.",
                    action="Cadastrar documento de registro, nota, matrícula ou comprovante do drone.",
                ),
            ],
        ),
        _regulatory_section(
            "decea",
            "DECEA - ICA 100-40 / SARPAS",
            REGULATORY_REFERENCES["decea_ica_100_40"],
            [
                _regulatory_item(
                    "Trilha temporal e geográfica",
                    "Período do voo e coordenadas registradas para apoiar avaliação de acesso ao espaço aéreo.",
                    "ok" if geo.get("point_count") and geo.get("started_at") and geo.get("finished_at") else "attention",
                    _period_label(geo) if geo.get("point_count") else "Telemetria geográfica insuficiente.",
                    action="Importar log com coordenadas e timestamps íntegros.",
                ),
                _document_regulatory_item(
                    document_evidence,
                    "sarpas_authorization",
                    "Autorização DECEA/SARPAS",
                    "Evidência de autorização, solicitação ou dispensa operacional de acesso ao espaço aéreo.",
                    action="Anexar autorização/SARPAS ou justificativa de dispensa validada pelo operador.",
                    manual_status="manual_required",
                ),
            ],
        ),
        _regulatory_section(
            "anatel",
            "ANATEL - Homologação do equipamento",
            REGULATORY_REFERENCES["anatel_homologation"],
            [
                _document_regulatory_item(
                    document_evidence,
                    "anatel_homologation",
                    "Homologação ANATEL",
                    "Comprovação de homologação dos equipamentos de radiocomunicação usados na operação.",
                    action="Cadastrar certificado/homologação ANATEL do drone, controle ou módulo de comunicação.",
                )
            ],
        ),
        _regulatory_section(
            "agrofit_bula",
            "AGROFIT / Bula - MAPA, ANVISA e IBAMA",
            REGULATORY_REFERENCES["agrofit"],
            [
                _regulatory_item(
                    "Registro oficial do produto",
                    "Número de registro, cultura e fonte da bula associados ao produto comercial.",
                    "ok" if label.registration_number and label.source_url else "attention",
                    f"Registro {label.registration_number or '-'}; fonte {label.source_url or label.source_system or '-'}",
                    action="Revisar contra AGROFIT/bula oficial antes de uso jurídico.",
                ),
                _regulatory_item(
                    "Limites agronômicos aplicados",
                    "Dose, vento, temperatura, umidade e distância ambiental usados pelo motor de conformidade.",
                    "ok" if _label_rules_complete(label) else "attention",
                    _label_rules_evidence(label),
                    action="Completar campos da bula oficial para produto, cultura e modalidade de aplicação.",
                ),
                _regulatory_item(
                    "Revisão manual da bula",
                    "Status interno de conferência humana da fonte oficial.",
                    "ok" if label.manual_review_status == "approved" else "manual_required",
                    label.get_manual_review_status_display(),
                    action="Aprovar manualmente a bula contra a fonte oficial antes do uso produtivo.",
                ),
            ],
        ),
        _regulatory_section(
            "icp_brasil",
            "ICP-Brasil / Assinatura PAdES",
            REGULATORY_REFERENCES["icp_brasil"],
            [_certificate_regulatory_item(certificate)],
        ),
        _regulatory_section(
            "lgpd_auditoria",
            "LGPD, auditoria e cadeia de custódia",
            REGULATORY_REFERENCES["lgpd"],
            [
                _regulatory_item(
                    "Hash e trilha de auditoria",
                    "Registro imutável do processamento, hashes e evidências do atestado.",
                    "ok" if audit_count else "attention",
                    f"{audit_count} evento(s) vinculados ao voo.",
                    action="Manter backup, cadeia de hashes e logs de acesso para auditoria.",
                ),
                _regulatory_item(
                    "Consulta pública minimizada",
                    "Portal público por QR code expõe somente evidências necessárias para verificação.",
                    "ok",
                    certificate_verification_url(flight_log),
                    action="Publicar política de privacidade e termos antes de piloto com dados reais.",
                ),
            ],
        ),
    ]

    section_statuses = [section["overall_status"] for section in sections]
    if any(status in {"requires_attention", "failed"} for status in section_statuses):
        overall_status = "requires_attention"
        label_text = "Requer evidências complementares"
    elif any(status in {"attention", "manual_required"} for status in section_statuses):
        overall_status = "attention"
        label_text = "Com validação manual"
    else:
        overall_status = "ready"
        label_text = "Evidências regulatórias organizadas"

    return {
        "schema_version": "2026-08-10.v1-regulatory-matrix",
        "overall_status": overall_status,
        "label": label_text,
        "sections": sections,
        "disclaimer": (
            "A matriz organiza evidências para auditoria. Ela não substitui licenças, autorizações, homologações "
            "ou validações formais exigidas por ANAC, DECEA, ANATEL, MAPA, ANVISA, IBAMA ou demais órgãos."
        ),
    }


def _regulatory_section(key, title, reference, items):
    statuses = [item["status"] for item in items]
    if any(status in {"expired", "missing", "failed"} for status in statuses):
        overall_status = "requires_attention"
        label = "Requer evidência"
    elif any(status in {"attention", "manual_required", "expiring", "unknown", "pending"} for status in statuses):
        overall_status = "attention"
        label = "Com ressalvas"
    else:
        overall_status = "ready"
        label = "Evidências registradas"
    return {
        "key": key,
        "title": title,
        "reference": reference,
        "overall_status": overall_status,
        "label": label,
        "items": items,
    }


def _regulatory_item(name, description, status, evidence, *, action="", required=True):
    return {
        "name": name,
        "description": description,
        "status": status,
        "status_label": _regulatory_status_label(status),
        "evidence": evidence,
        "action": action,
        "required": required,
    }


def _document_regulatory_item(document_evidence, document_type, name, description, *, action="", manual_status=None):
    item = next((doc for doc in document_evidence if doc.document_type == document_type), None)
    if not item:
        status = manual_status or "missing"
        return _regulatory_item(name, description, status, "Documento não capturado no dossiê.", action=action)
    evidence = (
        f"{item.title}; identificador: {item.identifier or '-'}; emissor: {item.issuer or '-'}; "
        f"vencimento: {item.expires_at.strftime('%d/%m/%Y') if item.expires_at else '-'}"
    )
    return _regulatory_item(name, description, item.status, evidence, action=action)


def _certificate_regulatory_item(certificate):
    if not certificate:
        return _regulatory_item(
            "PDF assinado PAdES/ICP-Brasil",
            "Assinatura digital do atestado e hash do PDF emitido.",
            "missing",
            "Atestado ainda não emitido.",
            action="Gerar certificado do voo e assinar o PDF.",
        )
    if certificate.signature_status == "failed":
        return _regulatory_item(
            "PDF assinado PAdES/ICP-Brasil",
            "Assinatura digital do atestado e hash do PDF emitido.",
            "failed",
            certificate.signature_error or "Falha registrada na assinatura.",
            action="Reprocessar após corrigir credenciais, certificado ou endpoint do provedor.",
        )
    if certificate.signature_provider == "stub-icp-brasil":
        return _regulatory_item(
            "PDF assinado PAdES/ICP-Brasil",
            "Assinatura digital do atestado e hash do PDF emitido.",
            "attention",
            f"{certificate.signature_evidence_label}; hash PDF {certificate.pdf_sha256 or '-'}",
            action="Substituir stub por assinatura Bry/Soluti ICP-Brasil em produção.",
        )
    return _regulatory_item(
        "PDF assinado PAdES/ICP-Brasil",
        "Assinatura digital do atestado e hash do PDF emitido.",
        "ok" if certificate.signature_status == "signed" else "pending",
        f"{certificate.signature_evidence_label}; protocolo {certificate.signature_operation_id or '-'}; hash PDF {certificate.pdf_sha256 or '-'}",
        action="Validar assinatura no provedor e manter evidências no dossiê.",
    )


def _regulatory_status_label(status):
    return {
        "ok": "Conforme por evidência",
        "valid": "Documento válido",
        "expiring": "Vence em breve",
        "expired": "Vencido",
        "unknown": "Sem vencimento informado",
        "missing": "Ausente",
        "attention": "Atenção",
        "manual_required": "Validação manual",
        "pending": "Pendente",
        "failed": "Falhou",
        "not_applicable": "Não aplicável",
    }.get(status, status)


def _mapa_operation_record_complete(flight_log, geo):
    required_values = [
        geo.get("started_at"),
        geo.get("finished_at"),
        geo.get("start"),
        geo.get("end"),
        flight_log.crop or flight_log.pesticide_label.crop,
        flight_log.treated_area_ha,
        flight_log.activity_type,
        flight_log.application_type,
        flight_log.pesticide_label.name,
        flight_log.applied_dose,
        flight_log.flight_height_m,
        flight_log.wind_speed_kmh,
        flight_log.temperature_c,
        flight_log.relative_humidity_pct,
        flight_log.drone.serial_number,
        flight_log.nozzle_model,
    ]
    return all(value not in [None, ""] for value in required_values)


def _label_rules_complete(label):
    required_values = [
        label.dose_min,
        label.dose_unit,
        label.min_wind_speed_kmh,
        label.max_wind_speed_kmh,
        label.max_temperature_c,
        label.min_relative_humidity_pct,
        label.water_body_buffer_m,
    ]
    return all(value not in [None, ""] for value in required_values)


def _label_rules_evidence(label):
    return (
        f"dose {_dose_expected_label(label)}; vento {_value_or_dash(label.min_wind_speed_kmh)}-"
        f"{_value_or_dash(label.max_wind_speed_kmh)} km/h; temperatura <= "
        f"{_value_or_dash(label.max_temperature_c)} C; umidade >= "
        f"{_value_or_dash(label.min_relative_humidity_pct)}%; corpo d'agua >= "
        f"{_value_or_dash(label.water_body_buffer_m)} m"
    )


def _aviation_item(name, description, status, evidence, *, required=False):
    return {
        "name": name,
        "description": description,
        "status": status,
        "status_label": _aviation_status_label(status),
        "evidence": evidence,
        "required": required,
    }


def _document_aviation_item(document_evidence, document_type, name, description):
    item = next((doc for doc in document_evidence if doc.document_type == document_type), None)
    if not item:
        return _aviation_item(name, description, "missing", "Documento não capturado no voo.", required=True)
    evidence = f"{item.title}; identificador: {item.identifier or '-'}; vencimento: {item.expires_at.strftime('%d/%m/%Y') if item.expires_at else '-'}"
    return _aviation_item(name, description, item.status, evidence, required=True)


def _manual_authorization_item(document_evidence):
    typed_item = next((doc for doc in document_evidence if doc.document_type == "sarpas_authorization"), None)
    if typed_item:
        evidence = f"{typed_item.title}; emissor: {typed_item.issuer or '-'}; identificador: {typed_item.identifier or '-'}"
        return _aviation_item(
            "Autorização operacional / acesso ao espaço aéreo",
            "Evidência de autorização, solicitação ou dispensa operacional relacionada ao acesso ao espaço aéreo.",
            typed_item.status,
            evidence,
            required=True,
        )
    markers = ("sarpas", "decea", "autorizacao", "autorização", "espaco aereo", "espaço aéreo")
    item = next(
        (
            doc
            for doc in document_evidence
            if doc.document_type == "other"
            and any(marker in f"{doc.title} {doc.identifier} {doc.issuer}".lower() for marker in markers)
        ),
        None,
    )
    if not item:
        return _aviation_item(
            "Autorização operacional / acesso ao espaço aéreo",
            "Evidência de autorização, solicitação ou dispensa operacional relacionada ao acesso ao espaço aéreo.",
            "manual_required",
            "Não há anexo específico de autorização/SARPAS no dossiê; validar manualmente antes de uso jurídico.",
            required=True,
        )
    evidence = f"{item.title}; emissor: {item.issuer or '-'}; identificador: {item.identifier or '-'}"
    return _aviation_item(
        "Autorização operacional / acesso ao espaço aéreo",
        "Evidência de autorização, solicitação ou dispensa operacional relacionada ao acesso ao espaço aéreo.",
        item.status,
        evidence,
        required=True,
    )


def _aviation_status_label(status):
    return {
        "ok": "Evidência registrada",
        "valid": "Válido",
        "expiring": "Vence em breve",
        "expired": "Vencido",
        "unknown": "Sem vencimento informado",
        "missing": "Ausente",
        "attention": "Atenção",
        "manual_required": "Validação manual necessária",
    }.get(status, status)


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
    normalized = {_normalize_header(header): header for header in headers}
    mapped = {}
    for target, aliases in ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                mapped[target] = normalized[alias]
                break
    return mapped


def _parse_row(item, source_by_target):
    timestamp = _parse_timestamp(item.get(source_by_target["timestamp"], ""))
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
        source_header = source_by_target.get(field, "")
        row[field] = _normalize_unit(field, source_header, _decimal(item.get(source_header, "")))
    return row


def _normalize_header(header):
    normalized = str(header or "").strip().lower()
    replacements = {
        " ": "_",
        "-": "_",
        "/": "_",
        "(": "_",
        ")": "_",
        "[": "_",
        "]": "_",
        ".": "_",
        "º": "",
        "°": "",
    }
    for old, new in replacements.items():
        normalized = normalized.replace(old, new)
    while "__" in normalized:
        normalized = normalized.replace("__", "_")
    return normalized.strip("_")


def _parse_timestamp(value):
    raw = str(value or "").strip()
    if not raw:
        return None
    parsed = dateparse.parse_datetime(raw)
    if parsed is not None:
        return parsed
    try:
        numeric = Decimal(raw.replace(",", "."))
    except (InvalidOperation, ValueError):
        return None
    if numeric > Decimal("100000000000"):
        numeric = numeric / Decimal("1000")
    try:
        return datetime.fromtimestamp(float(numeric), tz=dt_timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def _normalize_unit(field, source_header, value):
    if value is None:
        return None
    normalized_header = _normalize_header(source_header)
    if field == "speed_kmh" and (
        normalized_header.endswith("_m_s")
        or normalized_header.endswith("_ms")
        or "m_s" in normalized_header
        or "mps" in normalized_header
    ):
        return value * Decimal("3.6")
    if field == "pressure_bar" and normalized_header.endswith("_kpa"):
        return value / Decimal("100")
    return value


def _decimal(value):
    if value in [None, ""]:
        return None
    raw = str(value).strip().replace(",", ".")
    match = re.search(r"[-+]?\d+(?:\.\d+)?", raw)
    if not match:
        return None
    try:
        return Decimal(match.group(0))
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


def _data_hash(flight_log, check, schema_version="v2"):
    return _hash_payload(_data_hash_payload(flight_log, check, schema_version=schema_version))


def _data_hash_payload(flight_log, check, schema_version="v2"):
    document_evidence = list(flight_log.document_evidence.all())
    drift_risk = getattr(flight_log, "drift_risk", None)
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
    if schema_version == "v2":
        payload["schema_version"] = schema_version
        payload["pesticide_label"] = pesticide_label_payload(flight_log.pesticide_label)
    if schema_version == "v3":
        payload["schema_version"] = schema_version
        payload["pesticide_label"] = pesticide_label_payload(flight_log.pesticide_label)
        payload["drift_risk_prediction"] = drift_risk_payload(drift_risk)
    if document_evidence:
        payload["document_evidence"] = _document_evidence_payload(document_evidence)
    return payload


def _hash_payload(payload):
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _json_safe_payload(payload):
    return json.loads(json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str))


def pesticide_label_payload(label):
    return {
        "name": label.name,
        "registration_number": label.registration_number,
        "active_ingredient": label.active_ingredient,
        "crop": label.crop,
        "application_method": label.application_method,
        "dose_min": label.dose_min,
        "dose_max": label.dose_max,
        "dose_unit": label.dose_unit,
        "min_wind_speed_kmh": label.min_wind_speed_kmh,
        "max_wind_speed_kmh": label.max_wind_speed_kmh,
        "max_temperature_c": label.max_temperature_c,
        "min_relative_humidity_pct": label.min_relative_humidity_pct,
        "water_body_buffer_m": label.water_body_buffer_m,
        "source": label.source,
        "source_system": label.source_system,
        "source_url": label.source_url,
        "source_captured_at": label.source_captured_at,
        "source_hash_sha256": label.source_hash_sha256,
        "version_date": label.version_date,
        "manual_review_status": label.manual_review_status,
    }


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


def _pdf_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="Kicker",
            parent=styles["Normal"],
            textColor=colors.HexColor("#047857"),
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="CoverTitle",
            parent=styles["Title"],
            textColor=colors.HexColor("#0f172a"),
            fontName="Helvetica-Bold",
            fontSize=19,
            leading=23,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Section",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#0f172a"),
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            spaceBefore=4,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Body",
            parent=styles["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#334155"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="Cell",
            parent=styles["Normal"],
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#1e293b"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="CellBold",
            parent=styles["Cell"],
            fontName="Helvetica-Bold",
            textColor=colors.HexColor("#334155"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="Small",
            parent=styles["Normal"],
            fontSize=7,
            leading=9,
            textColor=colors.HexColor("#64748b"),
        )
    )
    return styles


def _dossier_cover_table(flight_log, verification_url, dossier_label, styles):
    qr = _qr_drawing(verification_url)
    title = [
        Paragraph("Dossiê Regulatório do Voo", styles["Kicker"]),
        Paragraph("AtestoAero - Cartório Digital da Deriva", styles["CoverTitle"]),
        Paragraph("Relatório regulatório de evidências do Atestado Digital de Conformidade de Deriva", styles["Body"]),
        Spacer(1, 8),
        Paragraph(f"<b>Status:</b> {dossier_label}", styles["Body"]),
        Paragraph(f"<b>ID:</b> {flight_log.verification_id}", styles["Small"]),
        Paragraph(f"<b>Emitido em:</b> {timezone.localtime(timezone.now()).strftime('%d/%m/%Y %H:%M:%S')}", styles["Small"]),
    ]
    table = Table([[title, qr]], colWidths=[360, 100])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    return table


def _section_title(title, styles):
    return Paragraph(title, styles["Section"])


def _styled_table(rows, col_widths, styles, header=False):
    rendered = []
    for row in rows:
        rendered.append([Paragraph(str(cell), styles["CellBold" if index == 0 else "Cell"]) for index, cell in enumerate(row)])
    table = Table(rendered, colWidths=col_widths, repeatRows=1 if header else 0)
    table.setStyle(_base_table_style(header=header))
    return table


def _base_table_style(header=False):
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ]
        )
    else:
        commands.append(("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f8fafc")))
    return TableStyle(commands)


def _compliance_table(check, styles):
    if not check:
        return _styled_table([["Regra", "Medido", "Esperado", "Status"], ["-", "-", "-", "Pendente"]], [115, 110, 155, 85], styles, header=True)
    rows = [["Regra", "Medido", "Esperado", "Status"]]
    rows.extend([[rule["name"], rule.get("measured", "-"), rule.get("expected", "-"), rule["status"]] for rule in check.evaluated_rules])
    return _styled_table(rows, [115, 110, 155, 85], styles, header=True)


def _document_table(document_evidence, styles):
    rows = [["Documento", "Situação", "Identificador", "Vencimento", "Hash do anexo"]]
    if not document_evidence:
        rows.append(["Evidência documental", "Não capturada", "-", "-", "-"])
    for item in document_evidence:
        rows.append(
            [
                f"{item.get_document_type_display()} - {item.title}",
                item.get_status_display(),
                item.identifier or "-",
                item.expires_at.strftime("%d/%m/%Y") if item.expires_at else "-",
                item.file_sha256 or "-",
            ]
        )
    return _styled_table(rows, [112, 70, 85, 68, 130], styles, header=True)


def _aviation_compliance_table(aviation_compliance, styles):
    rows = [["Evidência", "Status", "Registro"]]
    rows.extend(
        [
            [item["name"], item["status_label"], item["evidence"]]
            for item in aviation_compliance.get("items", [])
        ]
    )
    return _styled_table(rows, [130, 95, 240], styles, header=True)


def _regulatory_matrix_table(regulatory_matrix, styles):
    rows = [["Órgão/norma", "Status", "Principais evidências"]]
    for section in regulatory_matrix.get("sections", []):
        evidences = []
        for item in section.get("items", [])[:3]:
            evidences.append(f"{item['name']}: {item['status_label']}")
        rows.append([section["title"], section["label"], "; ".join(evidences)])
    return _styled_table(rows, [132, 78, 255], styles, header=True)


def _drift_risk_table(prediction, styles):
    if not prediction:
        return _styled_table(
            [["Indicador", "Resultado"], ["Score", "Pendente"], ["Modelo", DRIFT_RISK_MODEL_VERSION]],
            [125, 350],
            styles,
            header=True,
        )
    rows = [
        ["Indicador", "Resultado"],
        ["Score", f"{prediction.score}/100 - {prediction.label}"],
        ["Probabilidade estimada", f"{prediction.probability_pct}%"],
        ["Modelo", prediction.model_version],
        ["Resumo", prediction.summary],
    ]
    for factor in prediction.factors[:6]:
        rows.append([f"Fator: {factor.get('name')}", f"{factor.get('status')} · +{factor.get('points')} pts · {factor.get('explanation')}"])
    if prediction.recommendations:
        rows.append(["Recomendações", "; ".join(prediction.recommendations[:4])])
    return _styled_table(rows, [125, 350], styles, header=True)


def _audit_table(audit_events, styles):
    rows = [["Data/hora", "Ação", "Hash do evento"]]
    if not audit_events:
        rows.append(["-", "Nenhum evento de auditoria para este voo", "-"])
    for event in audit_events[:12]:
        rows.append([timezone.localtime(event.created_at).strftime("%d/%m/%Y %H:%M:%S"), event.action, event.event_hash])
    return _styled_table(rows, [85, 130, 250], styles, header=True)


def _document_evidence_totals(document_evidence):
    return {
        "total": len(document_evidence),
        "valid": sum(1 for item in document_evidence if item.status == "valid"),
        "expiring": sum(1 for item in document_evidence if item.status == "expiring"),
        "expired": sum(1 for item in document_evidence if item.status == "expired"),
        "missing": sum(1 for item in document_evidence if item.status == "missing"),
        "unknown": sum(1 for item in document_evidence if item.status == "unknown"),
    }


def _dossier_label(flight_log, integrity, document_totals):
    blockers = document_totals["expired"] + document_totals["missing"]
    warnings = document_totals["expiring"] + document_totals["unknown"]
    if flight_log.conformity_status == "red" or blockers or (integrity and not integrity["is_valid"]):
        return "Requer atenção"
    if flight_log.conformity_status == "yellow" or warnings or not integrity:
        return "Com ressalvas"
    return "Pronto para demonstração"


def _integrity_label(integrity):
    if not integrity:
        return "Pendente"
    return "Hashes conferem" if integrity["is_valid"] else "Divergência detectada"


def _signature_label(certificate):
    if not certificate:
        return "Pendente"
    if hasattr(certificate, "signature_evidence_label"):
        return certificate.signature_evidence_label
    return f"{certificate.signature_provider} / {certificate.get_signature_status_display()}"


def _signature_environment_label(certificate):
    if not certificate:
        return "Pendente"
    return getattr(certificate, "signature_environment_label", "Não informado")


def _signature_operation_id(certificate):
    if not certificate:
        return "Pendente"
    return getattr(certificate, "signature_operation_id", None) or "Pendente"


def _signature_operation_document_hash(certificate):
    if not certificate:
        return "-"
    return getattr(certificate, "signature_operation_document_hash", None) or "-"


def _signature_operation_document_name(certificate):
    if not certificate:
        return "-"
    return getattr(certificate, "signature_operation_document_name", None) or "-"


def _signature_response_mode(certificate):
    if not certificate:
        return "-"
    return getattr(certificate, "signature_response_mode", None) or "-"


def _signature_note(certificate):
    if not certificate:
        return "Assinatura digital pendente no momento de geração deste dossiê."
    if getattr(certificate, "is_signature_homologation", False):
        return (
            "Nota sobre assinatura: este documento registra assinatura PAdES realizada em ambiente de homologação Bry. "
            "Para uso jurídico em produção, a emissão deve ocorrer com certificado ICP-Brasil definitivo e endpoint produtivo."
        )
    return "Nota sobre assinatura: evidência PAdES registrada no atestado, vinculada aos hashes, protocolo e trilha de auditoria."


def _drift_risk_label(prediction):
    if not prediction:
        return "Pendente"
    return f"{prediction.score}/100 - {prediction.label}"


def _period_label(geo):
    return f"{_datetime_label(geo['started_at'])} até {_datetime_label(geo['finished_at'])}"


def _coordinates_label(geo):
    return f"Início: {_point_label(geo['start'])}\nFim: {_point_label(geo['end'])}"


def _weather_label(flight_log):
    direction = f"{flight_log.wind_direction_deg} graus" if flight_log.wind_direction_deg is not None else "-"
    return (
        f"Temperatura {flight_log.temperature_c} °C; umidade {flight_log.relative_humidity_pct}%; "
        f"vento {flight_log.wind_speed_kmh} km/h; direção {direction}"
    )


def _label_source_label(label):
    source_system = label.get_source_system_display() if getattr(label, "source_system", "") else "-"
    source = label.source or "-"
    if label.source_url:
        return f"{source_system} - {source} ({label.source_url})"
    return f"{source_system} - {source}"


def _point_label(point):
    if not point:
        return "-"
    return f"{point['lat']}, {point['lon']}"


def _bounds_label(bounds):
    if not bounds:
        return "-"
    return (
        f"Lat {bounds.get('min_latitude', '-')} / {bounds.get('max_latitude', '-')}; "
        f"Lon {bounds.get('min_longitude', '-')} / {bounds.get('max_longitude', '-')}"
    )


def _datetime_label(value):
    if not value:
        return "-"
    return timezone.localtime(value).strftime("%d/%m/%Y %H:%M:%S")


def _value_or_dash(value):
    return value if value not in [None, ""] else "-"


def _pdf_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(18 * mm, 10 * mm, "AtestoAero - Dossiê Regulatório do Voo")
    canvas.drawRightString(192 * mm, 10 * mm, f"Página {doc.page}")
    canvas.restoreState()
