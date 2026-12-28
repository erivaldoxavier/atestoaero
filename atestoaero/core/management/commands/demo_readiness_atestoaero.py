from django.conf import settings
from django.core.management.base import BaseCommand
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from atestoaero.core.models import Certificate, FlightLog
from atestoaero.core.regulatory import regulatory_report_payload, validate_audit_chain
from atestoaero.core.services import certificate_integrity, certificate_verification_url


class Command(BaseCommand):
    help = "Valida se a instância está pronta para uma demonstração institucional."

    def add_arguments(self, parser):
        parser.add_argument("--verification-id", help="Código de verificação do voo usado na demo.")
        parser.add_argument("--public-url", help="URL pública esperada para QR code e portal público.")

    def handle(self, *args, **options):
        self.failed = 0
        self.warned = 0
        self.public_url = (options.get("public_url") or getattr(settings, "ATESTOAERO_PUBLIC_BASE_URL", "")).rstrip("/")

        self.stdout.write("AtestoAero demo readiness")
        self.stdout.write(f"Horário: {timezone.now().isoformat()}")
        self.stdout.write("")

        flight = self._select_flight(options.get("verification_id"))
        if not flight:
            self.fail("Voo demonstrável", "nenhum voo processado com certificado encontrado")
            self._finish()
            return

        self.ok("Voo demonstrável", str(flight.verification_id))
        if not flight.is_publicly_available:
            self.fail("Consulta pública", "voo privado, revogado ou expirado")
        self._check_public_base_url(flight)
        self._check_certificate(flight)
        self._check_integrity(flight)
        self._check_pages(flight)
        self._check_regulatory_payload(flight)
        self._check_audit_chain()
        self._finish()

    def ok(self, label, detail=""):
        self.stdout.write(self.style.SUCCESS(f"[OK]   {label}{self._detail(detail)}"))

    def warn(self, label, detail=""):
        self.warned += 1
        self.stdout.write(self.style.WARNING(f"[WARN] {label}{self._detail(detail)}"))

    def fail(self, label, detail=""):
        self.failed += 1
        self.stdout.write(self.style.ERROR(f"[FAIL] {label}{self._detail(detail)}"))

    def _detail(self, detail):
        return f" - {detail}" if detail else ""

    def _select_flight(self, verification_id):
        queryset = (
            FlightLog.objects.select_related("certificate", "drone", "pesticide_label")
            .filter(status="processed", certificate__isnull=False)
            .exclude(certificate__pdf="")
            .order_by("-certificate__signed_at", "-created_at")
        )
        if verification_id:
            return queryset.filter(verification_id=verification_id).first()

        bry_signed = queryset.filter(
            certificate__signature_provider="bry",
            certificate__signature_status="signed",
        ).first()
        return bry_signed or queryset.first()

    def _check_public_base_url(self, flight):
        if not self.public_url:
            self.fail("URL pública base", "configure ATESTOAERO_PUBLIC_BASE_URL")
            return
        if self.public_url.startswith("http://localhost") or self.public_url.startswith("http://127.0.0.1"):
            self.warn("URL pública base", f"{self.public_url} não abre no celular fora da máquina")
        elif self.public_url.startswith("https://"):
            self.ok("URL pública base", self.public_url)
        else:
            self.warn("URL pública base", f"{self.public_url} deveria usar HTTPS")

        verification_url = certificate_verification_url(flight)
        if str(flight.verification_id) in verification_url:
            self.ok("URL do QR code", verification_url)
        else:
            self.fail("URL do QR code", verification_url)

    def _check_certificate(self, flight):
        certificate = flight.certificate
        if certificate.signature_status != "signed":
            self.fail("Assinatura digital", certificate.get_signature_status_display())
            if certificate.signature_error:
                self.fail("Erro da assinatura", certificate.signature_error)
            return

        self.ok("Assinatura digital", certificate.signature_evidence_label)
        if certificate.signature_provider == "bry":
            self.ok("Provedor Bry/PAdES", certificate.signature_operation_id or "sem protocolo")
            if certificate.signature_environment == "homologation":
                self.warn("Ambiente Bry", "homologação; bom para prova técnica, não para produção jurídica")
            elif certificate.signature_environment == "production":
                self.ok("Ambiente Bry", "produção")
        elif certificate.signature_provider in {"stub", "stub-icp-brasil"}:
            self.warn("Provedor de assinatura", "stub local; usar Bry/Soluti real na apresentação final")

        if certificate.signature_operation_document_hash:
            self.ok("Hash retornado pela Bry", certificate.signature_operation_document_hash)
        else:
            self.warn("Hash retornado pela Bry", "não registrado nos metadados")

    def _check_integrity(self, flight):
        integrity = certificate_integrity(flight.certificate)
        if integrity and integrity.get("is_valid"):
            self.ok("Integridade do atestado", "hashes conferem")
            return
        self.fail("Integridade do atestado", str(integrity))

    def _check_pages(self, flight):
        verification_id = str(flight.verification_id)
        public_client = Client(HTTP_HOST="localhost")
        private_client = Client(HTTP_HOST="localhost")
        if flight.created_by_id:
            private_client.force_login(flight.created_by)

        private_pages = [
            ("Dashboard", reverse("dashboard"), "AtestoAero"),
            ("Detalhe do voo", reverse("flight_detail", args=[verification_id]), "Assinatura digital PAdES"),
            ("Dossiê regulatório", reverse("flight_dossier", args=[verification_id]), "Dossie"),
            ("Pacote JSON", reverse("regulatory_report", args=[verification_id]), "signature_evidence_label"),
            ("Pacote ZIP", reverse("regulatory_package", args=[verification_id]), ""),
        ]
        public_pages = [
            ("Consulta pública", reverse("public_consultation"), "Consulta"),
            ("Portal público", reverse("verify", args=[verification_id]), "Atestado AtestoAero válido"),
        ]

        for label, url, expected in private_pages:
            self._check_page(private_client, label, url, expected)
        for label, url, expected in public_pages:
            self._check_page(public_client, label, url, expected)

        public_pdf = public_client.get(reverse("certificate_pdf", args=[verification_id]))
        if public_pdf.status_code == 302:
            self.ok("PDF do atestado protegido", "login obrigatório")
        else:
            self.fail("PDF do atestado protegido", f"HTTP {public_pdf.status_code}")
        self._check_pdf(private_client, "PDF privado do atestado", reverse("certificate_pdf", args=[verification_id]))
        self._check_pdf(private_client, "PDF do dossiê", reverse("flight_dossier_pdf", args=[verification_id]))
        self._check_zip(private_client, "Pacote ZIP regulatório", reverse("regulatory_package", args=[verification_id]))

    def _check_page(self, client, label, url, expected):
        response = client.get(url)
        if response.status_code != 200:
            self.fail(label, f"HTTP {response.status_code}")
            return
        content = response.content.decode("utf-8", errors="ignore")
        if expected and expected not in content:
            self.warn(label, f"HTTP 200, mas não encontrou '{expected}'")
            return
        self.ok(label, f"HTTP {response.status_code}")

    def _check_pdf(self, client, label, url):
        response = client.get(url)
        content_type = response.get("Content-Type", "")
        content = self._response_body(response)
        if response.status_code == 200 and "application/pdf" in content_type and content.startswith(b"%PDF"):
            self.ok(label, f"{len(content)} bytes")
            return
        self.fail(label, f"HTTP {response.status_code}; {content_type}")

    def _check_zip(self, client, label, url):
        response = client.get(url)
        content_type = response.get("Content-Type", "")
        content = self._response_body(response)
        if response.status_code == 200 and "application/zip" in content_type and content.startswith(b"PK"):
            self.ok(label, f"{len(content)} bytes")
            return
        self.fail(label, f"HTTP {response.status_code}; {content_type}")

    def _response_body(self, response):
        if getattr(response, "streaming", False):
            return b"".join(response.streaming_content)
        return response.content

    def _check_regulatory_payload(self, flight):
        payload = regulatory_report_payload(flight)
        required_paths = [
            ("Registro MAPA 298/2021", payload.get("operation_record_mapa_298_2021")),
            ("Evidência geográfica", payload.get("geographic_evidence")),
            ("IA preditiva", payload.get("drift_risk_prediction")),
            ("ICA 100-40", payload.get("aviation_compliance_ica_100_40")),
            ("Certificado", payload.get("certificate")),
        ]
        for label, value in required_paths:
            self.ok(label) if value else self.fail(label, "ausente no JSON regulatório")

        certificate = payload.get("certificate") or {}
        if certificate.get("signature_evidence_label"):
            self.ok("Evidência de assinatura no JSON", certificate["signature_evidence_label"])
        else:
            self.fail("Evidência de assinatura no JSON", "signature_evidence_label ausente")

    def _check_audit_chain(self):
        chain = validate_audit_chain()
        if chain.get("is_valid"):
            self.ok("Cadeia de auditoria", f"{chain.get('checked')} eventos verificados")
        else:
            self.fail("Cadeia de auditoria", chain.get("message", "inválida"))

    def _finish(self):
        self.stdout.write("")
        if self.failed:
            self.stdout.write(self.style.ERROR(f"Resultado demo: FAIL ({self.failed} falhas, {self.warned} avisos)"))
            raise SystemExit(1)
        if self.warned:
            self.stdout.write(self.style.WARNING(f"Resultado demo: WARN ({self.warned} avisos)"))
            return
        self.stdout.write(self.style.SUCCESS("Resultado demo: OK"))
