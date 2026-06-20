import base64
import json
import mimetypes
import uuid
from dataclasses import dataclass, field
from urllib import error, request

from django.conf import settings
from django.utils import timezone


class SignatureError(Exception):
    pass


@dataclass
class SignatureResult:
    signed_pdf: bytes
    provider: str
    protocol: str
    signed_at: object
    metadata: dict = field(default_factory=dict)


class BaseSignatureProvider:
    code = "base"

    def sign_pdf(self, pdf_bytes, *, filename, verification_id, data_sha256):
        raise NotImplementedError


class StubSignatureProvider(BaseSignatureProvider):
    code = "stub-icp-brasil"

    def sign_pdf(self, pdf_bytes, *, filename, verification_id, data_sha256):
        protocol = f"DEMO-{verification_id}"
        return SignatureResult(
            signed_pdf=pdf_bytes,
            provider=self.code,
            protocol=protocol,
            signed_at=timezone.now(),
            metadata={
                "mode": "local-demo",
                "warning": "PDF sem assinatura ICP-Brasil real. Use apenas para demonstracao.",
                "data_sha256": data_sha256,
            },
        )


class ConfigurablePadesProvider(BaseSignatureProvider):
    def __init__(self, code):
        self.code = code

    def sign_pdf(self, pdf_bytes, *, filename, verification_id, data_sha256):
        endpoint = getattr(settings, "SIGNATURE_API_URL", "")
        token = getattr(settings, "SIGNATURE_API_TOKEN", "")
        timeout = getattr(settings, "SIGNATURE_API_TIMEOUT", 45)
        file_field = getattr(settings, "SIGNATURE_API_FILE_FIELD", "file")

        if not endpoint or not token:
            raise SignatureError(
                "SIGNATURE_API_URL e SIGNATURE_API_TOKEN precisam estar configurados para assinatura ICP-Brasil."
            )

        extra_fields = _signature_extra_fields()
        fields = {
            "verification_id": str(verification_id),
            "data_sha256": data_sha256,
            "signature_format": "PAdES",
            "profile": getattr(settings, "SIGNATURE_PADES_PROFILE", "ICP-Brasil"),
            "provider": self.code,
            **extra_fields,
        }
        body, content_type = _multipart_body(fields, file_field, filename, pdf_bytes)
        auth_header = getattr(settings, "SIGNATURE_API_AUTH_HEADER", "Authorization")
        auth_prefix = getattr(settings, "SIGNATURE_API_AUTH_PREFIX", "Bearer")
        auth_value = f"{auth_prefix} {token}".strip() if auth_prefix else token
        headers = {
            auth_header: auth_value,
            "Content-Type": content_type,
            "Accept": "application/pdf, application/json",
            "X-AtestoAero-Verification-Id": str(verification_id),
            "X-AtestoAero-Data-SHA256": data_sha256,
        }
        req = request.Request(endpoint, data=body, headers=headers, method="POST")

        try:
            with request.urlopen(req, timeout=timeout) as response:
                response_body = response.read()
                response_type = response.headers.get("Content-Type", "")
        except error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            raise SignatureError(f"Falha HTTP na assinatura ICP-Brasil: {exc.code} {details}") from exc
        except error.URLError as exc:
            raise SignatureError(f"Falha de conexao com provedor de assinatura: {exc.reason}") from exc

        signed_pdf, protocol, metadata = _parse_signature_response(response_body, response_type)
        return SignatureResult(
            signed_pdf=signed_pdf,
            provider=self.code,
            protocol=protocol or f"{self.code.upper()}-{verification_id}",
            signed_at=timezone.now(),
            metadata={
                "endpoint": endpoint,
                "response_content_type": response_type,
                "file_field": file_field,
                "extra_fields": sorted(extra_fields.keys()),
                **metadata,
            },
        )


def get_signature_provider():
    provider = getattr(settings, "SIGNATURE_PROVIDER", "stub").lower()
    if provider in {"stub", "demo", "stub-icp-brasil"}:
        return StubSignatureProvider()
    if provider in {"bry", "soluti", "generic"}:
        return ConfigurablePadesProvider(provider)
    raise SignatureError(f"Provedor de assinatura desconhecido: {provider}")


def _multipart_body(fields, file_field, filename, file_bytes):
    boundary = f"----AtestoAero{uuid.uuid4().hex}"
    chunks = []
    for name, value in fields.items():
        chunks.extend(
            [
                f"--{boundary}\r\n".encode("utf-8"),
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"),
                f"{value}\r\n".encode("utf-8"),
            ]
        )
    content_type = mimetypes.guess_type(filename)[0] or "application/pdf"
    chunks.extend(
        [
            f"--{boundary}\r\n".encode("utf-8"),
            (
                f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
                f"Content-Type: {content_type}\r\n\r\n"
            ).encode("utf-8"),
            file_bytes,
            b"\r\n",
            f"--{boundary}--\r\n".encode("utf-8"),
        ]
    )
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def _signature_extra_fields():
    raw = getattr(settings, "SIGNATURE_API_EXTRA_FIELDS", "{}") or "{}"
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SignatureError("SIGNATURE_API_EXTRA_FIELDS precisa ser um JSON valido.") from exc
    if not isinstance(payload, dict):
        raise SignatureError("SIGNATURE_API_EXTRA_FIELDS precisa ser um objeto JSON.")
    return {str(key): "" if value is None else str(value) for key, value in payload.items()}


def _parse_signature_response(response_body, response_type):
    if "application/pdf" in response_type.lower() or response_body.startswith(b"%PDF"):
        return response_body, "", {"response_mode": "binary-pdf"}

    try:
        payload = json.loads(response_body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise SignatureError("Provedor retornou resposta que nao e PDF nem JSON valido.") from exc

    encoded_pdf = (
        payload.get("signed_pdf_base64")
        or payload.get("signedPdfBase64")
        or payload.get("pdf_base64")
        or payload.get("document")
    )
    if not encoded_pdf:
        raise SignatureError("Resposta JSON do provedor nao contem PDF assinado em base64.")

    try:
        signed_pdf = base64.b64decode(encoded_pdf)
    except ValueError as exc:
        raise SignatureError("PDF assinado retornado pelo provedor nao esta em base64 valido.") from exc

    protocol = (
        payload.get("protocol")
        or payload.get("signature_protocol")
        or payload.get("transaction_id")
        or payload.get("signature_id")
        or ""
    )
    metadata = {key: value for key, value in payload.items() if key not in {"signed_pdf_base64", "signedPdfBase64", "pdf_base64", "document"}}
    metadata["response_mode"] = "json-base64"
    return signed_pdf, protocol, metadata
