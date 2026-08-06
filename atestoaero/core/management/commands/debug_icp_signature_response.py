import hashlib
import io
import json
from urllib import error, request

from django.conf import settings
from django.core.management.base import BaseCommand
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from atestoaero.core.signatures import (
    SignatureError,
    _resolve_auth_token,
    _signature_extra_fields,
    _signature_extra_headers,
    _signature_request_body,
)


class Command(BaseCommand):
    help = "Envia PDF de teste ao provedor ICP-Brasil e imprime resposta redigida para diagnostico."

    def handle(self, *args, **options):
        endpoint = getattr(settings, "SIGNATURE_API_URL", "")
        timeout = getattr(settings, "SIGNATURE_API_TIMEOUT", 45)
        request_mode = getattr(settings, "SIGNATURE_API_REQUEST_MODE", "multipart").lower()
        provider = getattr(settings, "SIGNATURE_PROVIDER", "stub")
        pdf_bytes = self._sample_pdf()
        data_sha = hashlib.sha256(pdf_bytes).hexdigest()

        self.stdout.write("AtestoAero ICP-Brasil response debug")
        self.stdout.write(f"Provider: {provider}")
        self.stdout.write(f"Endpoint: {endpoint}")
        self.stdout.write(f"Request mode: {request_mode}")
        self.stdout.write(f"Sample SHA-256: {data_sha}")

        try:
            token, auth_metadata = _resolve_auth_token(timeout)
            extra_fields = _signature_extra_fields(request_mode)
            fields = {
                "verification_id": "homologacao-atestoaero-debug",
                "data_sha256": data_sha,
                "signature_format": "PAdES",
                "profile": getattr(settings, "SIGNATURE_PADES_PROFILE", "ADRB"),
                "provider": provider,
                **extra_fields,
            }
            body, content_type, request_metadata = _signature_request_body(
                request_mode,
                fields,
                "atestoaero-homologacao-debug.pdf",
                pdf_bytes,
            )
        except SignatureError as exc:
            self.stderr.write(self.style.ERROR(f"Resultado: FAIL - {exc}"))
            raise SystemExit(1)

        auth_header = getattr(settings, "SIGNATURE_API_AUTH_HEADER", "Authorization")
        auth_prefix = getattr(settings, "SIGNATURE_API_AUTH_PREFIX", "Bearer")
        auth_value = f"{auth_prefix} {token}".strip() if auth_prefix else token
        headers = {
            auth_header: auth_value,
            "Content-Type": content_type,
            "Accept": "application/pdf, application/json",
            "X-AtestoAero-Verification-Id": "homologacao-atestoaero-debug",
            "X-AtestoAero-Data-SHA256": data_sha,
        }
        headers.update(_signature_extra_headers())
        req = request.Request(endpoint, data=body, headers=headers, method="POST")

        self.stdout.write(f"Request metadata: {request_metadata}")
        self.stdout.write(f"Auth metadata: {auth_metadata}")

        try:
            with request.urlopen(req, timeout=timeout) as response:
                response_body = response.read()
                response_type = response.headers.get("Content-Type", "")
                response_status = response.status
        except error.HTTPError as exc:
            response_body = exc.read()
            response_type = exc.headers.get("Content-Type", "")
            response_status = exc.code
        except error.URLError as exc:
            self.stderr.write(self.style.ERROR(f"Resultado: FAIL - falha de conexao: {exc.reason}"))
            raise SystemExit(1)

        self.stdout.write(f"HTTP status: {response_status}")
        self.stdout.write(f"Content-Type: {response_type or '-'}")
        self.stdout.write(f"Body bytes: {len(response_body)}")

        if response_body.startswith(b"%PDF"):
            self.stdout.write(self.style.SUCCESS("Resposta: PDF binario retornado."))
            self.stdout.write(f"PAdES markers: {self._signature_marker_label(response_body)}")
            return

        try:
            payload = json.loads(response_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.stdout.write("Resposta nao e JSON nem PDF. Primeiros bytes redigidos:")
            self.stdout.write(response_body[:300].decode("utf-8", errors="replace"))
            return

        self.stdout.write("Resposta JSON redigida:")
        self.stdout.write(json.dumps(self._redact(payload), indent=2, ensure_ascii=False))
        follow_url = self._first_follow_url(payload)
        if follow_url:
            self.stdout.write("Seguindo primeiro link de resultado retornado pela Bry...")
            follow_req = request.Request(
                follow_url,
                headers={
                    auth_header: auth_value,
                    "Accept": "application/pdf, application/json",
                },
            )
            try:
                with request.urlopen(follow_req, timeout=timeout) as response:
                    follow_body = response.read()
                    follow_type = response.headers.get("Content-Type", "")
                    follow_status = response.status
            except error.HTTPError as exc:
                follow_body = exc.read()
                follow_type = exc.headers.get("Content-Type", "")
                follow_status = exc.code
            self.stdout.write(f"Follow HTTP status: {follow_status}")
            self.stdout.write(f"Follow Content-Type: {follow_type or '-'}")
            self.stdout.write(f"Follow body bytes: {len(follow_body)}")
            if follow_body.startswith(b"%PDF"):
                self.stdout.write(self.style.SUCCESS("Follow retornou PDF binario."))
                self.stdout.write(f"PAdES markers: {self._signature_marker_label(follow_body)}")
                return
            try:
                follow_payload = json.loads(follow_body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self.stdout.write(follow_body[:300].decode("utf-8", errors="replace"))
                return
            self.stdout.write("Follow JSON redigido:")
            self.stdout.write(json.dumps(self._redact(follow_payload), indent=2, ensure_ascii=False))

    def _sample_pdf(self):
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        pdf.setTitle("AtestoAero Debug ICP-Brasil")
        pdf.drawString(72, 780, "AtestoAero - Debug de resposta ICP-Brasil")
        pdf.drawString(72, 760, "Este PDF diagnostica o contrato de resposta do provedor.")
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
            sensitive = (
                "token" in lowered
                or "secret" in lowered
                or "pin" in lowered
                or "senha" in lowered
                or "pdf" in lowered
                or "document" in lowered
                or "base64" in lowered
                or len(value) > 180
            )
            if sensitive:
                return f"<redigido:{len(value)} chars>"
        return value

    def _first_follow_url(self, payload):
        if not isinstance(payload, dict):
            return ""
        documents = payload.get("documentos")
        if not isinstance(documents, list):
            return ""
        for document in documents:
            if not isinstance(document, dict):
                continue
            links = document.get("links")
            if not isinstance(links, list):
                continue
            for link in links:
                if isinstance(link, dict) and link.get("href"):
                    return link["href"]
        return ""

    def _signature_marker_label(self, pdf_bytes):
        markers = []
        if b"/ByteRange" in pdf_bytes:
            markers.append("ByteRange")
        if b"/Sig" in pdf_bytes:
            markers.append("Sig")
        return ", ".join(markers) if markers else "nao detectados"
