import os
import secrets
from datetime import timedelta
from pathlib import Path
import time

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from atestoaero.core.models import Certificate, Drone, FlightLog, OperatorDocument, PesticideLabel
from atestoaero.core.regulatory import regulatory_report_payload, validate_audit_chain
from atestoaero.core.services import certificate_integrity, process_flight_log


class Command(BaseCommand):
    help = "Executa um smoke test funcional do MVP: paginas, upload, PDF, dossie, portal publico e relatorio JSON."

    def add_arguments(self, parser):
        parser.add_argument("--keep-data", action="store_true", help="Mantem os registros criados pelo teste.")

    def handle(self, *args, **options):
        self.failed = 0
        self.created_flight = None
        self.created_documents = []
        self.keep_data = options["keep_data"]

        self.stdout.write("Smoke test AtestoAero")
        self.stdout.write(f"Horario: {timezone.now().isoformat()}")
        self.stdout.write("")

        os.environ.setdefault("ATESTOAERO_DEMO_PASSWORD", secrets.token_urlsafe(24))
        call_command("seed_mvp", demo_user=True, verbosity=0)

        user = self._get_demo_user()
        client = Client(HTTP_HOST="localhost")
        client.force_login(user)
        self._assert("Login demo interno", "_auth_user_id" in client.session)

        self._test_authenticated_pages(client)
        self._test_document_flow(client, user)
        self._test_flight_upload_processing(client)
        self._test_public_and_report_pages(client)
        self._test_regulatory_integrity()

        if not self.keep_data:
            self._cleanup()

        self.stdout.write("")
        if self.failed:
            self.stdout.write(self.style.ERROR(f"Resultado: FAIL ({self.failed} falhas)"))
            raise SystemExit(1)
        self.stdout.write(self.style.SUCCESS("Resultado: OK"))

    def ok(self, label, detail=""):
        self.stdout.write(self.style.SUCCESS(f"[OK]   {label}{self._detail(detail)}"))

    def fail(self, label, detail=""):
        self.failed += 1
        self.stdout.write(self.style.ERROR(f"[FAIL] {label}{self._detail(detail)}"))

    def _assert(self, label, condition, detail=""):
        if condition:
            self.ok(label, detail)
        else:
            self.fail(label, detail)

    def _detail(self, detail):
        return f" - {detail}" if detail else ""

    def _get_demo_user(self):
        return get_user_model().objects.get(username="demo@atestoaero.com.br")

    def _test_authenticated_pages(self, client):
        pages = [
            ("Dashboard", reverse("dashboard")),
            ("Linhas HTMX do dashboard", reverse("dashboard_rows")),
            ("Upload", reverse("upload")),
            ("Documentos", reverse("documents")),
            ("Novo documento", reverse("document_create")),
            ("Consulta publica", reverse("public_consultation")),
        ]
        for label, url in pages:
            response = client.get(url)
            self._assert(label, response.status_code == 200, f"HTTP {response.status_code}")

    def _test_document_flow(self, client, user):
        OperatorDocument.objects.filter(
            owner=user,
            document_type="anac_license",
            identifier="QA-ANAC-001",
        ).delete()
        content = b"Documento operacional QA AtestoAero"
        uploaded = SimpleUploadedFile("qa-documento.txt", content, content_type="text/plain")
        expires_at = timezone.localdate() + timedelta(days=180)
        response = client.post(
            reverse("document_create"),
            data={
                "document_type": "anac_license",
                "title": "QA Habilitacao ANAC",
                "identifier": "QA-ANAC-001",
                "issuer": "ANAC",
                "issued_at": str(timezone.localdate()),
                "expires_at": str(expires_at),
                "notes": "Documento criado pelo smoke test.",
                "file": uploaded,
            },
            follow=False,
        )
        self._assert("Criar documento do operador", response.status_code == 302, f"HTTP {response.status_code}")
        document = OperatorDocument.objects.filter(owner=user, title="QA Habilitacao ANAC").order_by("-id").first()
        self._assert("Hash do documento", bool(document and document.file_sha256), document.file_sha256 if document else "")
        if document:
            self.created_documents.append(document.pk)
            edit_response = client.get(reverse("document_edit", args=[document.pk]))
            self._assert("Editar documento", edit_response.status_code == 200, f"HTTP {edit_response.status_code}")

    def _test_flight_upload_processing(self, client):
        sample_path = Path("sample_smartfarm.kml")
        if not sample_path.exists():
            self.fail("Arquivo KML de teste", str(sample_path))
            return

        drone = Drone.objects.first()
        label = PesticideLabel.objects.first()
        self._assert("Drone seed", bool(drone), str(drone) if drone else "")
        self._assert("Bula seed", bool(label), str(label) if label else "")
        if not drone or not label:
            return

        uploaded = SimpleUploadedFile(
            "qa-smartfarm.kml",
            sample_path.read_bytes(),
            content_type="application/vnd.google-earth.kml+xml",
        )
        response = client.post(
            reverse("upload"),
            data={
                "drone": drone.pk,
                "pesticide_label": label.pk,
                "operator_name": "Operador QA",
                "farm_name": "Fazenda QA Smoke",
                "field_name": "Talhao QA",
                "crop": "soja",
                "treated_area_ha": "18.75",
                "activity_type": "pesticide",
                "application_type": "foliar",
                "product_class": "fungicide",
                "applied_volume_l": "28.12",
                "applied_dose": "1.500",
                "dose_unit": "L/ha",
                "flight_height_m": "4.00",
                "wind_speed_kmh": "6.5",
                "wind_direction_deg": "135",
                "temperature_c": "27.0",
                "relative_humidity_pct": "62.0",
                "water_body_distance_m": "400",
                "nozzle_model": "XR 110015 leque plano",
                "original_file": uploaded,
            },
            follow=False,
        )
        self._assert("Upload de log KML", response.status_code == 302, f"HTTP {response.status_code}")

        self.created_flight = FlightLog.objects.filter(farm_name="Fazenda QA Smoke").order_by("-id").first()
        self._assert("Registro de voo criado", bool(self.created_flight), str(self.created_flight.verification_id) if self.created_flight else "")
        if not self.created_flight:
            return

        for _ in range(30):
            self.created_flight.refresh_from_db()
            has_pdf = Certificate.objects.filter(flight_log=self.created_flight).exclude(pdf="").exists()
            if self.created_flight.status == "processed" and has_pdf:
                break
            if self.created_flight.status == "failed":
                break
            time.sleep(1)

        self.created_flight.refresh_from_db()
        has_pdf = Certificate.objects.filter(flight_log=self.created_flight).exclude(pdf="").exists()
        if self.created_flight.status != "processed" or not has_pdf:
            process_flight_log(self.created_flight)

        self.created_flight.refresh_from_db()
        self._assert("Processamento do voo", self.created_flight.status == "processed", self.created_flight.status)
        self._assert("Semaforo de conformidade", self.created_flight.conformity_status in {"green", "yellow", "red"}, self.created_flight.conformity_status)
        self._assert("Pontos de telemetria", self.created_flight.telemetry_points.count() > 0, str(self.created_flight.telemetry_points.count()))
        self._assert("Evidencia documental congelada", self.created_flight.document_evidence.count() >= 9, str(self.created_flight.document_evidence.count()))
        risk_prediction = getattr(self.created_flight, "drift_risk", None)
        self._assert("Predicao IA de deriva", bool(risk_prediction), "")
        if risk_prediction:
            self._assert("Score IA valido", 0 <= risk_prediction.score <= 100, str(risk_prediction.score))
            self._assert("Fatores IA explicaveis", bool(risk_prediction.factors), "")

        certificate = getattr(self.created_flight, "certificate", None)
        self._assert("Certificado gerado", bool(certificate), "")
        if certificate:
            self._assert("PDF armazenado", bool(certificate.pdf and certificate.pdf.name), certificate.pdf.name)
            self._assert("Hash do PDF", len(certificate.pdf_sha256) == 64, certificate.pdf_sha256)
            self._assert("Assinatura registrada", certificate.signature_status in {"signed", "failed", "pending"}, certificate.signature_status)

    def _test_public_and_report_pages(self, client):
        if not self.created_flight:
            return
        verification_id = str(self.created_flight.verification_id)
        publish_response = client.post(reverse("publish_flight", args=[verification_id]), follow=False)
        self._assert("Publicar consulta", publish_response.status_code == 302, f"HTTP {publish_response.status_code}")
        self.created_flight.refresh_from_db()
        self._assert("Consulta publicada", self.created_flight.is_publicly_available, self.created_flight.public_status)
        public_client = Client(HTTP_HOST="localhost")
        pages = [
            ("Detalhe operacional", reverse("flight_detail", args=[verification_id])),
            ("Status HTMX do voo", reverse("flight_processing_status", args=[verification_id])),
            ("Dossie Regulatorio do Voo", reverse("flight_dossier", args=[verification_id])),
            ("PDF do Dossie Regulatorio do Voo", reverse("flight_dossier_pdf", args=[verification_id])),
            ("Pacote regulatorio JSON", reverse("regulatory_report", args=[verification_id])),
            ("Pacote regulatorio ZIP", reverse("regulatory_package", args=[verification_id])),
        ]
        for label, url in pages:
            response = client.get(url)
            self._assert(label, response.status_code == 200, f"HTTP {response.status_code}")

        public_response = public_client.get(reverse("verify", args=[verification_id]))
        self._assert("Portal publico", public_response.status_code == 200, f"HTTP {public_response.status_code}")
        pdf_response = public_client.get(reverse("certificate_pdf", args=[verification_id]))
        self._assert("PDF privado exige login", pdf_response.status_code == 302, f"HTTP {pdf_response.status_code}")

        dossier_pdf_response = client.get(reverse("flight_dossier_pdf", args=[verification_id]))
        self._assert("Content-Type PDF do dossie", "application/pdf" in dossier_pdf_response.get("Content-Type", ""), dossier_pdf_response.get("Content-Type", ""))

        report_response = client.get(reverse("regulatory_report", args=[verification_id]))
        self._assert("Content-Type JSON regulatorio", "application/json" in report_response.get("Content-Type", ""), report_response.get("Content-Type", ""))
        self._assert("Download JSON regulatorio", "attachment;" in report_response.get("Content-Disposition", ""), report_response.get("Content-Disposition", ""))

        package_response = client.get(reverse("regulatory_package", args=[verification_id]))
        self._assert("Content-Type ZIP regulatorio", "application/zip" in package_response.get("Content-Type", ""), package_response.get("Content-Type", ""))
        self._assert("Download ZIP regulatorio", "attachment;" in package_response.get("Content-Disposition", ""), package_response.get("Content-Disposition", ""))
        self._assert("Arquivo ZIP regulatorio", package_response.content.startswith(b"PK"), str(package_response.content[:4]))

        consultation_response = public_client.post(
            reverse("public_consultation"),
            data={"verification_code": f"http://localhost:8000/verify/{verification_id}/"},
            follow=False,
        )
        self._assert("Consulta publica redireciona", consultation_response.status_code == 302, f"HTTP {consultation_response.status_code}")
        self._assert("Consulta publica destino", consultation_response.headers.get("Location") == reverse("verify", args=[verification_id]), consultation_response.headers.get("Location", ""))

    def _test_regulatory_integrity(self):
        if not self.created_flight:
            return
        certificate = getattr(self.created_flight, "certificate", None)
        integrity = certificate_integrity(certificate) if certificate else None
        self._assert("Integridade do certificado", bool(integrity and integrity["is_valid"]), str(integrity))

        payload = regulatory_report_payload(self.created_flight)
        self._assert("Relatorio possui voo", payload.get("flight", {}).get("verification_id") == str(self.created_flight.verification_id))
        self._assert("Relatorio possui certificado", bool(payload.get("certificate", {}).get("pdf_sha256")))
        operation_record = payload.get("operation_record_mapa_298_2021", {})
        self._assert("Relatorio possui registro MAPA 298", bool(operation_record), "")
        self._assert("Registro MAPA possui dose", str(operation_record.get("applied_dose")) == "1.500", str(operation_record.get("applied_dose")))
        self._assert("Registro MAPA possui ponta", operation_record.get("nozzle_model") == "XR 110015 leque plano", operation_record.get("nozzle_model", ""))
        risk_record = payload.get("drift_risk_prediction", {})
        self._assert("Relatorio possui IA preditiva", bool(risk_record and risk_record.get("model_version")), str(risk_record))
        self._assert("IA possui fatores explicaveis", bool(risk_record.get("factors")), "")
        aviation_record = payload.get("aviation_compliance_ica_100_40", {})
        self._assert("Relatorio possui ICA 100-40", aviation_record.get("reference", {}).get("code") == "ICA 100-40", str(aviation_record))
        self._assert("ICA 100-40 possui evidencias", bool(aviation_record.get("items")), "")
        regulatory_matrix = payload.get("regulatory_compliance_matrix", {})
        self._assert("Relatorio possui matriz regulatoria", regulatory_matrix.get("schema_version") == "2026-08-10.v1-regulatory-matrix", str(regulatory_matrix))
        matrix_sections = {section.get("key") for section in regulatory_matrix.get("sections", [])}
        for key in ["mapa_298", "anac", "decea", "anatel", "agrofit_bula", "icp_brasil", "lgpd_auditoria"]:
            self._assert(f"Matriz possui {key}", key in matrix_sections, str(matrix_sections))

        chain = validate_audit_chain()
        self._assert("Cadeia de auditoria valida", chain.get("is_valid"), chain.get("message", ""))

    def _cleanup(self):
        if self.created_flight:
            self.created_flight.delete()
            self.ok("Limpeza do voo QA")
        if self.created_documents:
            OperatorDocument.objects.filter(pk__in=self.created_documents).delete()
            self.ok("Limpeza dos documentos QA", str(len(self.created_documents)))
        OperatorDocument.objects.filter(
            document_type="anac_license",
            identifier="QA-ANAC-001",
        ).delete()

