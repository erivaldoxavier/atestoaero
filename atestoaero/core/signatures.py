import base64
import json
import mimetypes
import uuid
from dataclasses import dataclass, field
from urllib.parse import urlencode, urlparse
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
        timeout = getattr(settings, "SIGNATURE_API_TIMEOUT", 45)
        request_mode = getattr(settings, "SIGNATURE_API_REQUEST_MODE", "multipart").lower()

        if not endpoint:
            raise SignatureError("SIGNATURE_API_URL precisa estar configurado para assinatura ICP-Brasil.")
        parsed_endpoint = urlparse(endpoint)
        if parsed_endpoint.scheme not in {"http", "https"} or not parsed_endpoint.netloc:
            raise SignatureError(
                "SIGNATURE_API_URL precisa ser uma URL HTTP/HTTPS valida do provedor de assinatura ICP-Brasil."
            )
        token, auth_metadata = _resolve_auth_token(timeout)

        extra_fields = _signature_extra_fields(request_mode)
        fields = {
            "verification_id": str(verification_id),
            "data_sha256": data_sha256,
            "signature_format": "PAdES",
            "profile": getattr(settings, "SIGNATURE_PADES_PROFILE", "ADRB"),
            "provider": self.code,
            **extra_fields,
        }
        body, content_type, request_metadata = _signature_request_body(request_mode, fields, filename, pdf_bytes)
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
        headers.update(_signature_extra_headers())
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

        follow_url, operation_protocol, operation_metadata = _signature_follow_url(response_body, response_type)
        if follow_url:
            follow_req = request.Request(
                follow_url,
                headers={
                    auth_header: auth_value,
                    "Accept": "application/pdf, application/json",
                },
                method="GET",
            )
            try:
                with request.urlopen(follow_req, timeout=timeout) as response:
                    response_body = response.read()
                    response_type = response.headers.get("Content-Type", "")
            except error.HTTPError as exc:
                details = exc.read().decode("utf-8", errors="replace")
                raise SignatureError(f"Falha HTTP ao buscar PDF assinado ICP-Brasil: {exc.code} {details}") from exc
            except error.URLError as exc:
                raise SignatureError(f"Falha de conexao ao buscar PDF assinado: {exc.reason}") from exc
        else:
            operation_protocol = ""
            operation_metadata = {}

        signed_pdf, protocol, metadata = _parse_signature_response(response_body, response_type)
        _validate_signed_pdf(signed_pdf, provider=self.code, original_pdf=pdf_bytes)
        return SignatureResult(
            signed_pdf=signed_pdf,
            provider=self.code,
            protocol=protocol or operation_protocol or f"{self.code.upper()}-{verification_id}",
            signed_at=timezone.now(),
            metadata={
                "endpoint": endpoint,
                "response_content_type": response_type,
                **auth_metadata,
                **request_metadata,
                "extra_fields": sorted(extra_fields.keys()),
                **operation_metadata,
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
    chunks = _multipart_field_chunks(boundary, fields)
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


def _multipart_fields_body(fields):
    boundary = f"----AtestoAero{uuid.uuid4().hex}"
    chunks = _multipart_field_chunks(boundary, fields)
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def _multipart_field_chunks(boundary, fields):
    chunks = []
    for name, value in fields.items():
        chunks.extend(
            [
                f"--{boundary}\r\n".encode("utf-8"),
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"),
                f"{value}\r\n".encode("utf-8"),
            ]
        )
    return chunks


def _json_base64_body(fields, filename, file_bytes):
    payload, metadata = _json_base64_payload(fields, filename, file_bytes)
    return json.dumps(payload).encode("utf-8"), "application/json", metadata


def _json_base64_payload(fields, filename, file_bytes):
    root_field = getattr(settings, "SIGNATURE_API_JSON_ROOT_FIELD", "")
    pdf_field = getattr(settings, "SIGNATURE_API_PDF_BASE64_FIELD", "pdf_base64")
    filename_field = getattr(settings, "SIGNATURE_API_FILENAME_FIELD", "filename")
    encoded_pdf = base64.b64encode(file_bytes).decode("ascii")
    context = {
        **fields,
        filename_field: filename,
        "filename": filename,
        pdf_field: encoded_pdf,
        "pdf_base64": encoded_pdf,
    }
    payload_template = getattr(settings, "SIGNATURE_API_PAYLOAD_TEMPLATE", "")
    if payload_template:
        payload = _render_payload_template(payload_template, context)
        return payload, {
            "request_mode": "json_base64",
            "json_root_field": "",
            "pdf_base64_field": pdf_field,
            "filename_field": filename_field,
            "payload_template": True,
        }

    payload = {
        **fields,
        filename_field: filename,
        pdf_field: encoded_pdf,
    }
    if root_field:
        payload = {root_field: payload}
    return payload, {
        "request_mode": "json_base64",
        "json_root_field": root_field,
        "pdf_base64_field": pdf_field,
        "filename_field": filename_field,
    }


def _form_json_body(fields, filename, file_bytes):
    root_field = getattr(settings, "SIGNATURE_API_JSON_ROOT_FIELD", "")
    if not root_field:
        raise SignatureError("SIGNATURE_API_JSON_ROOT_FIELD precisa estar configurado para form_json.")
    payload, metadata = _json_base64_payload(fields, filename, file_bytes)
    root_payload = payload.get(root_field, payload) if isinstance(payload, dict) else payload
    body = urlencode({root_field: json.dumps(root_payload)}).encode("utf-8")
    metadata = {
        **metadata,
        "request_mode": "form_json",
        "form_json_field": root_field,
    }
    return body, "application/x-www-form-urlencoded", metadata


def _multipart_json_body(fields, filename, file_bytes):
    root_field = getattr(settings, "SIGNATURE_API_JSON_ROOT_FIELD", "")
    if not root_field:
        raise SignatureError("SIGNATURE_API_JSON_ROOT_FIELD precisa estar configurado para multipart_json.")
    payload, metadata = _json_base64_payload(fields, filename, file_bytes)
    root_payload = payload.get(root_field, payload) if isinstance(payload, dict) else payload
    body, content_type = _multipart_fields_body({root_field: json.dumps(root_payload)})
    metadata = {
        **metadata,
        "request_mode": "multipart_json",
        "form_json_field": root_field,
    }
    return body, content_type, metadata


def _multipart_json_file_body(fields, filename, file_bytes):
    root_field = getattr(settings, "SIGNATURE_API_JSON_ROOT_FIELD", "")
    if not root_field:
        raise SignatureError("SIGNATURE_API_JSON_ROOT_FIELD precisa estar configurado para multipart_json_file.")
    payload, metadata = _json_base64_payload(fields, filename, b"")
    root_payload = payload.get(root_field, payload) if isinstance(payload, dict) else payload
    file_field = getattr(settings, "SIGNATURE_API_FILE_FIELD", "documento[0]")
    body, content_type = _multipart_body({root_field: json.dumps(root_payload)}, file_field, filename, file_bytes)
    metadata = {
        **metadata,
        "request_mode": "multipart_json_file",
        "form_json_field": root_field,
        "file_field": file_field,
    }
    return body, content_type, metadata


def _signature_request_body(request_mode, fields, filename, pdf_bytes):
    if request_mode in {"multipart", "form", "form-data"}:
        file_field = getattr(settings, "SIGNATURE_API_FILE_FIELD", "file")
        body, content_type = _multipart_body(fields, file_field, filename, pdf_bytes)
        return body, content_type, {"request_mode": "multipart", "file_field": file_field}
    if request_mode in {"json", "json_base64", "base64"}:
        return _json_base64_body(fields, filename, pdf_bytes)
    if request_mode in {"form_json", "form-json", "form"}:
        return _form_json_body(fields, filename, pdf_bytes)
    if request_mode in {"multipart_json", "multipart-json"}:
        return _multipart_json_body(fields, filename, pdf_bytes)
    if request_mode in {"multipart_json_file", "multipart-json-file"}:
        return _multipart_json_file_body(fields, filename, pdf_bytes)
    raise SignatureError(
        "SIGNATURE_API_REQUEST_MODE precisa ser 'multipart', 'json_base64', 'form_json', "
        "'multipart_json' ou 'multipart_json_file'."
    )


def _render_payload_template(raw_template, context):
    try:
        template = json.loads(raw_template)
    except json.JSONDecodeError as exc:
        raise SignatureError("SIGNATURE_API_PAYLOAD_TEMPLATE precisa ser um JSON valido.") from exc
    return _render_template_value(template, context)


def _render_template_value(value, context):
    if isinstance(value, dict):
        return {key: _render_template_value(item, context) for key, item in value.items()}
    if isinstance(value, list):
        return [_render_template_value(item, context) for item in value]
    if isinstance(value, str):
        rendered = value
        for key, item in context.items():
            placeholder = "{{" + key + "}}"
            if rendered == placeholder:
                return item
            rendered = rendered.replace(placeholder, str(item))
        return rendered
    return value


def _resolve_auth_token(timeout):
    auth_mode = getattr(settings, "SIGNATURE_AUTH_MODE", "bearer_token").lower()
    if auth_mode in {"bearer", "bearer_token", "token", "api_token"}:
        token = getattr(settings, "SIGNATURE_API_TOKEN", "")
        if not token:
            raise SignatureError("SIGNATURE_API_TOKEN precisa estar configurado para assinatura ICP-Brasil.")
        return token, {"auth_mode": "bearer_token"}
    if auth_mode in {"oauth", "oauth_client_credentials", "client_credentials"}:
        token = _oauth_client_credentials_token(timeout)
        return token, {"auth_mode": "oauth_client_credentials"}
    raise SignatureError("SIGNATURE_AUTH_MODE precisa ser 'bearer_token' ou 'oauth_client_credentials'.")


def _oauth_client_credentials_token(timeout):
    token_url = getattr(settings, "SIGNATURE_OAUTH_TOKEN_URL", "")
    client_id = getattr(settings, "SIGNATURE_OAUTH_CLIENT_ID", "")
    client_secret = getattr(settings, "SIGNATURE_OAUTH_CLIENT_SECRET", "")
    auth_method = getattr(settings, "SIGNATURE_OAUTH_AUTH_METHOD", "basic").lower()

    if not token_url or not client_id or not client_secret:
        raise SignatureError(
            "SIGNATURE_OAUTH_TOKEN_URL, SIGNATURE_OAUTH_CLIENT_ID e SIGNATURE_OAUTH_CLIENT_SECRET "
            "precisam estar configurados para OAuth client_credentials."
        )

    fields = {
        "grant_type": "client_credentials",
        **_json_env_dict("SIGNATURE_OAUTH_EXTRA_FIELDS"),
    }
    scope = getattr(settings, "SIGNATURE_OAUTH_SCOPE", "")
    audience = getattr(settings, "SIGNATURE_OAUTH_AUDIENCE", "")
    if scope:
        fields["scope"] = scope
    if audience:
        fields["audience"] = audience

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    if auth_method == "basic":
        credential = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = f"Basic {credential}"
    elif auth_method in {"body", "post"}:
        fields["client_id"] = client_id
        fields["client_secret"] = client_secret
    else:
        raise SignatureError("SIGNATURE_OAUTH_AUTH_METHOD precisa ser 'basic' ou 'body'.")

    req = request.Request(token_url, data=urlencode(fields).encode("utf-8"), headers=headers, method="POST")
    try:
        with request.urlopen(req, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise SignatureError(f"Falha HTTP ao obter token OAuth: {exc.code} {details}") from exc
    except error.URLError as exc:
        raise SignatureError(f"Falha de conexao ao obter token OAuth: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise SignatureError("Token endpoint OAuth retornou JSON invalido.") from exc

    access_token = payload.get("access_token")
    if not access_token:
        raise SignatureError("Token endpoint OAuth nao retornou access_token.")
    return access_token


def _signature_extra_fields(request_mode):
    payload = _json_env_dict("SIGNATURE_API_EXTRA_FIELDS")
    kms_data = _kms_data_from_settings()
    if kms_data:
        configured_kms_data = payload.get("kms_data", {})
        if configured_kms_data and not isinstance(configured_kms_data, dict):
            raise SignatureError("SIGNATURE_API_EXTRA_FIELDS.kms_data precisa ser um objeto JSON.")
        payload["kms_data"] = {**configured_kms_data, **kms_data}
    if request_mode in {
        "json",
        "json_base64",
        "base64",
        "form_json",
        "form-json",
        "multipart_json",
        "multipart-json",
        "multipart_json_file",
        "multipart-json-file",
    }:
        return payload
    return {str(key): "" if value is None else str(value) for key, value in payload.items()}


def _kms_data_from_settings():
    kms_data = {}
    pin_base64 = getattr(settings, "SIGNATURE_KMS_PIN_BASE64", "")
    raw_pin = getattr(settings, "SIGNATURE_KMS_PIN", "")
    token = getattr(settings, "SIGNATURE_KMS_TOKEN", "")
    certificate_uuid = getattr(settings, "SIGNATURE_KMS_CERTIFICATE_UUID", "")
    certificate_uuid_field = getattr(settings, "SIGNATURE_KMS_CERTIFICATE_UUID_FIELD", "uuid_certificado")

    if pin_base64:
        kms_data["pin"] = pin_base64
    elif raw_pin:
        kms_data["pin"] = base64.b64encode(raw_pin.encode("utf-8")).decode("ascii")
    if token:
        kms_data["token"] = token
    if certificate_uuid:
        kms_data[certificate_uuid_field] = certificate_uuid
    return kms_data


def _signature_extra_headers():
    payload = _json_env_dict("SIGNATURE_API_EXTRA_HEADERS")
    return {str(key): "" if value is None else str(value) for key, value in payload.items()}


def _json_env_dict(setting_name):
    raw = getattr(settings, setting_name, "{}") or "{}"
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SignatureError(f"{setting_name} precisa ser um JSON valido.") from exc
    if not isinstance(payload, dict):
        raise SignatureError(f"{setting_name} precisa ser um objeto JSON.")
    return payload


def _parse_signature_response(response_body, response_type):
    if "application/pdf" in response_type.lower() or response_body.startswith(b"%PDF"):
        return response_body, "", {"response_mode": "binary-pdf"}

    try:
        payload = json.loads(response_body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise SignatureError("Provedor retornou resposta que nao e PDF nem JSON valido.") from exc

    encoded_pdf = _first_payload_value(payload, getattr(settings, "SIGNATURE_API_RESPONSE_PDF_FIELDS", []))
    if not encoded_pdf:
        raise SignatureError("Resposta JSON do provedor nao contem PDF assinado em base64.")

    try:
        signed_pdf = base64.b64decode(encoded_pdf)
    except ValueError as exc:
        raise SignatureError("PDF assinado retornado pelo provedor nao esta em base64 valido.") from exc

    protocol = _first_payload_value(payload, getattr(settings, "SIGNATURE_API_RESPONSE_PROTOCOL_FIELDS", [])) or ""
    hidden_fields = set(getattr(settings, "SIGNATURE_API_RESPONSE_PDF_FIELDS", []))
    metadata = {key: value for key, value in payload.items() if key not in hidden_fields}
    metadata["response_mode"] = "json-base64"
    return signed_pdf, protocol, metadata


def _signature_follow_url(response_body, response_type):
    if "json" not in response_type.lower():
        return "", "", {}
    try:
        payload = json.loads(response_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "", "", {}
    documents = payload.get("documentos")
    if not isinstance(documents, list):
        return "", "", {}
    for document in documents:
        if not isinstance(document, dict):
            continue
        links = document.get("links")
        if not isinstance(links, list):
            continue
        for link in links:
            if not isinstance(link, dict) or not link.get("href"):
                continue
            operation_id = payload.get("identificador") or ""
            document_hash = document.get("hash") or ""
            return (
                link["href"],
                operation_id,
                {
                    "response_mode": "json-operation-followed",
                    "operation_id": operation_id,
                    "operation_signature_count": payload.get("quantidadeAssinaturas"),
                    "operation_document_hash": document_hash,
                    "operation_document_name": document.get("nomeArquivo") or "",
                    "operation_follow_rel": link.get("rel") or "",
                },
            )
    return "", "", {}


def _first_payload_value(payload, names):
    for name in names:
        value = _payload_path_value(payload, name)
        if value not in [None, ""]:
            return value
    return None


def _payload_path_value(payload, name):
    if not isinstance(payload, dict):
        return None
    if "." in name:
        current = payload
        for part in name.split("."):
            if not isinstance(current, dict) or part not in current:
                return None
            current = current[part]
        return current
    if name in payload:
        return payload[name]
    return _recursive_payload_value(payload, name)


def _recursive_payload_value(payload, name):
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key == name:
                return value
            nested = _recursive_payload_value(value, name)
            if nested not in [None, ""]:
                return nested
    if isinstance(payload, list):
        for item in payload:
            nested = _recursive_payload_value(item, name)
            if nested not in [None, ""]:
                return nested
    return None


def _validate_signed_pdf(signed_pdf, *, provider, original_pdf):
    if not signed_pdf.startswith(b"%PDF"):
        raise SignatureError("Provedor retornou arquivo que nao parece ser um PDF.")
    if provider not in {"stub", "stub-icp-brasil", "demo"}:
        if signed_pdf == original_pdf:
            raise SignatureError("Provedor retornou PDF identico ao original; assinatura PAdES nao foi aplicada.")
        if b"/ByteRange" not in signed_pdf and b"/Sig" not in signed_pdf:
            raise SignatureError("PDF retornado nao contem marcadores basicos de assinatura PDF/PAdES.")
