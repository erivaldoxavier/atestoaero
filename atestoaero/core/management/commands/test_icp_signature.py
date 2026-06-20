import hashlib
import io

from django.core.management.base import BaseCommand
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from atestoaero.core.signatures import SignatureError, get_signature_provider


class Command(BaseCommand):
    help = "Executa teste de homologacao do provedor de assinatura PAdES/ICP-Brasil configurado."

    def handle(self, *args, **options):
        provider = get_signature_provider()
        pdf_bytes = self._sample_pdf()
        data_sha = hashlib.sha256(pdf_bytes).hexdigest()
        self.stdout.write("AtestoAero ICP-Brasil signature test")
        self.stdout.write(f"Provider: {provider.code}")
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
        self.stdout.write(self.style.SUCCESS("Resultado: OK - provedor retornou PDF assinado/emitido"))
        self.stdout.write(f"Protocol: {result.protocol or '-'}")
        self.stdout.write(f"Signed SHA-256: {signed_sha}")

    def _sample_pdf(self):
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        pdf.setTitle("AtestoAero Homologacao ICP-Brasil")
        pdf.drawString(72, 780, "AtestoAero - PDF de homologacao PAdES/ICP-Brasil")
        pdf.drawString(72, 760, "Este arquivo valida o contrato tecnico do provedor de assinatura.")
        pdf.showPage()
        pdf.save()
        return buffer.getvalue()
