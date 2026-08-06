import hashlib
import io
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from atestoaero.core.signatures import SignatureError, get_signature_provider


class Command(BaseCommand):
    help = "Executa teste de homologacao do provedor de assinatura PAdES/ICP-Brasil configurado."

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            default="output/pdf/homologacao-icp-brasil-assinado.pdf",
            help="Caminho para salvar o PDF retornado pelo provedor.",
        )
        parser.add_argument(
            "--strict",
            action="store_true",
            help="Falha se o provedor estiver em modo stub/demo.",
        )

    def handle(self, *args, **options):
        provider = get_signature_provider()
        if options["strict"] and provider.code == "stub-icp-brasil":
            self.stderr.write(self.style.ERROR("Resultado: FAIL - SIGNATURE_PROVIDER esta em modo stub/demo."))
            raise SystemExit(1)

        pdf_bytes = self._sample_pdf()
        data_sha = hashlib.sha256(pdf_bytes).hexdigest()
        self.stdout.write("AtestoAero ICP-Brasil signature test")
        self.stdout.write(f"Provider: {provider.code}")
        self.stdout.write(f"Request mode: {getattr(settings, 'SIGNATURE_API_REQUEST_MODE', 'multipart')}")
        self.stdout.write(f"Sample SHA-256: {data_sha}")
        try:
            result = provider.sign_pdf(
                pdf_bytes,
                filename="atestoaero-homologacao.pdf",
                verification_id="homologacao-atestoaero",
                data_sha256=data_sha,
            )
        except SignatureError as exc:
            self.stderr.write(self.style.ERROR(f"Resultado: FAIL - {exc}"))
            raise SystemExit(1)

        signed_sha = hashlib.sha256(result.signed_pdf).hexdigest()
        output_path = Path(options["output"])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(result.signed_pdf)
        self.stdout.write(self.style.SUCCESS("Resultado: OK - provedor retornou PDF assinado/emitido"))
        self.stdout.write(f"Protocol: {result.protocol or '-'}")
        self.stdout.write(f"Signed SHA-256: {signed_sha}")
        self.stdout.write(f"Output: {output_path}")
        self.stdout.write(f"PAdES markers: {self._signature_marker_label(result.signed_pdf)}")

    def _sample_pdf(self):
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        pdf.setTitle("AtestoAero Homologacao ICP-Brasil")
        pdf.drawString(72, 780, "AtestoAero - PDF de homologacao PAdES/ICP-Brasil")
        pdf.drawString(72, 760, "Este arquivo valida o contrato tecnico do provedor de assinatura.")
        pdf.showPage()
        pdf.save()
        return buffer.getvalue()

    def _signature_marker_label(self, pdf_bytes):
        markers = []
        if b"/ByteRange" in pdf_bytes:
            markers.append("ByteRange")
        if b"/Sig" in pdf_bytes:
            markers.append("Sig")
        return ", ".join(markers) if markers else "nao detectados"
