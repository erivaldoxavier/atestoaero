import hashlib
import io
import json
from urllib.parse import parse_qs

from django.conf import settings
from django.core.management.base import BaseCommand
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from atestoaero.core.signatures import SignatureError, _signature_extra_fields, _signature_request_body


class Command(BaseCommand):
    help = "Exibe um preview seguro do payload enviado ao provedor ICP-Brasil, sem chamar a API."

    def handle(self, *args, **options):
        request_mode = getattr(settings, "SIGNATURE_API_REQUEST_MODE", "multipart").lower()
        provider = getattr(settings, "SIGNATURE_PROVIDER", "stub")
        pdf_bytes = self._sample_pdf()
        data_sha = hashlib.sha256(pdf_bytes).hexdigest()
        fields = {
            "verification_id": "homologacao-atestoaero",
            "data_sha256": data_sha,
            "signature_format": "PAdES",
            "profile": getattr(settings, "SIGNATURE_PADES_PROFILE", "ICP-Brasil"),
            "provider": provider,
            **_signature_extra_fields(request_mode),
        }

        try:
            body, content_type, metadata = _signature_request_body(
                request_mode,
                fields,
                "atestoaero-homologacao.pdf",
                pdf_bytes,
            )
        except SignatureError as exc:
            self.stderr.write(self.style.ERROR(f"Resultado: FAIL - {exc}"))
            raise SystemExit(1)

        self.stdout.write("AtestoAero ICP-Brasil payload preview")
        self.stdout.write(f"Provider: {provider}")
        self.stdout.write(f"Request mode: {request_mode}")
        self.stdout.write(f"Content-Type: {content_type}")
        self.stdout.write(f"Body bytes: {len(body)}")
        self.stdout.write(f"Metadata: {metadata}")

        if content_type == "application/x-www-form-urlencoded":
            form_payload = parse_qs(body.decode("utf-8"), keep_blank_values=True)
            redacted_form = {}
            for key, values in form_payload.items():
                rendered_values = []
                for value in values:
                    try:
                        rendered_values.append(self._redact(json.loads(value)))
                    except json.JSONDecodeError:
                        rendered_values.append(self._redact(value, key))
                redacted_form[key] = rendered_values[0] if len(rendered_values) == 1 else rendered_values
            self.stdout.write(json.dumps(redacted_form, indent=2, ensure_ascii=False))
            return

        multipart_json = self._multipart_json_field(
            body,
            content_type,
            metadata.get("form_json_field") or getattr(settings, "SIGNATURE_API_JSON_ROOT_FIELD", ""),
        )
        if multipart_json is not None:
            self.stdout.write(json.dumps(self._redact(multipart_json), indent=2, ensure_ascii=False))
            self.stdout.write("Arquivo PDF omitido no preview para evitar despejar bytes binarios.")
            return

        if "json" not in content_type:
            self.stdout.write("Payload multipart omitido no preview para evitar despejar bytes do PDF.")
            return

        payload = json.loads(body.decode("utf-8"))
        redacted = self._redact(payload)
        self.stdout.write(json.dumps(redacted, indent=2, ensure_ascii=False))

    def _sample_pdf(self):
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        pdf.setTitle("AtestoAero Homologacao ICP-Brasil")
        pdf.drawString(72, 780, "AtestoAero - Preview de payload ICP-Brasil")
        pdf.drawString(72, 760, "Este arquivo nao e enviado ao provedor neste comando.")
        pdf.showPage()
        pdf.save()
        return buffer.getvalue()

    def _redact(self, value, key_name=""):
        if isinstance(value, dict):
            return {key: self._redact(item, key) for key, item in value.items()}
        if isinstance(value, list):
            return [self._redact(item, key_name) for item in value]
        if isinstance(value, str):
            lowered = key_name.lower()
            sensitive_key = (
                "pdf" in lowered
                or "base64" in lowered
                or "document" in lowered
                or "arquivo" in lowered
                or "pin" in lowered
                or "uuid" in lowered
                or lowered in {"file", "token", "secret"}
                or lowered.endswith("_file")
                or lowered.endswith("_token")
                or lowered.endswith("_secret")
            )
            if sensitive_key or len(value) > 160:
                return f"<redigido:{len(value)} chars>"
        return value

    def _multipart_json_field(self, body, content_type, field_name):
        if "multipart/form-data" not in content_type or not field_name:
            return None
        marker = "boundary="
        if marker not in content_type:
            return None
        boundary = ("--" + content_type.split(marker, 1)[1]).encode("utf-8")
        field_header = f'name="{field_name}"'.encode("utf-8")
        for part in body.split(boundary):
            if field_header not in part:
                continue
            _, _, value = part.partition(b"\r\n\r\n")
            value = value.rsplit(b"\r\n", 1)[0].strip()
            try:
                return json.loads(value.decode("utf-8"))
            except json.JSONDecodeError:
                return {"raw": value.decode("utf-8", errors="replace")}
        return None
