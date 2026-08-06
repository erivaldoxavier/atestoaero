import base64
import re
import uuid

from django.conf import settings
from django.core.management.base import BaseCommand

from atestoaero.core.signatures import SignatureError, _signature_extra_fields


class Command(BaseCommand):
    help = "Valida a configuracao local de BRy KMS sem chamar a API nem expor PIN/token."

    def handle(self, *args, **options):
        provider = getattr(settings, "SIGNATURE_PROVIDER", "stub")
        request_mode = getattr(settings, "SIGNATURE_API_REQUEST_MODE", "")
        certificate_uuid = getattr(settings, "SIGNATURE_KMS_CERTIFICATE_UUID", "")
        certificate_uuid_field = getattr(settings, "SIGNATURE_KMS_CERTIFICATE_UUID_FIELD", "")
        pin = getattr(settings, "SIGNATURE_KMS_PIN", "")
        pin_base64 = getattr(settings, "SIGNATURE_KMS_PIN_BASE64", "")
        token = getattr(settings, "SIGNATURE_KMS_TOKEN", "")

        self.stdout.write("AtestoAero BRy KMS config")
        self.stdout.write(f"Provider: {provider}")
        self.stdout.write(f"Request mode: {request_mode or '-'}")

        failures = []
        warnings = []

        if provider != "bry":
            warnings.append("SIGNATURE_PROVIDER nao esta como bry.")
        if request_mode != "multipart_json_file":
            warnings.append("Para BRy PDF/KMS, SIGNATURE_API_REQUEST_MODE recomendado e multipart_json_file.")
        if certificate_uuid_field != "uuid_certificado":
            warnings.append("A BRy confirmou o campo do certificado como uuid_certificado.")

        if certificate_uuid:
            try:
                uuid.UUID(certificate_uuid)
                self.stdout.write(self.style.SUCCESS("UUID do certificado: OK"))
            except ValueError:
                failures.append("SIGNATURE_KMS_CERTIFICATE_UUID nao parece ser um UUID valido.")
        else:
            failures.append("SIGNATURE_KMS_CERTIFICATE_UUID ausente.")

        configured_credentials = [bool(pin), bool(pin_base64), bool(token)]
        if sum(configured_credentials) == 0:
            failures.append("Informe SIGNATURE_KMS_PIN_BASE64, SIGNATURE_KMS_PIN ou SIGNATURE_KMS_TOKEN.")
        elif sum(configured_credentials) > 1:
            warnings.append("Mais de uma credencial KMS foi informada; prefira apenas uma.")

        if pin_base64:
            try:
                base64.b64decode(pin_base64, validate=True)
                self.stdout.write(self.style.SUCCESS("PIN Base64: OK"))
            except ValueError:
                failures.append("SIGNATURE_KMS_PIN_BASE64 nao e Base64 valido.")
        if pin:
            if re.search(r"\s", pin):
                warnings.append("SIGNATURE_KMS_PIN contem espaco/quebra; confirme se faz parte do PIN.")
            encoded = base64.b64encode(pin.encode("utf-8")).decode("ascii")
            self.stdout.write(self.style.SUCCESS(f"PIN cru: OK; Base64 calculado tem {len(encoded)} caracteres."))
        if token:
            if not re.fullmatch(r"[0-9a-fA-F]+", token):
                warnings.append("SIGNATURE_KMS_TOKEN geralmente e hexadecimal; confira com a BRy.")
            self.stdout.write(self.style.SUCCESS("Token KMS: preenchido"))

        try:
            fields = _signature_extra_fields(request_mode or "form_json")
        except SignatureError as exc:
            failures.append(str(exc))
            fields = {}

        kms_data = fields.get("kms_data") if isinstance(fields, dict) else None
        if isinstance(kms_data, dict):
            self.stdout.write(f"kms_data campos: {', '.join(sorted(kms_data.keys())) or '-'}")
            if "uuid_certificado" not in kms_data:
                failures.append("kms_data precisa conter uuid_certificado para o endpoint BRy PDF/KMS informado.")
        else:
            failures.append("kms_data nao foi montado como objeto JSON.")

        for warning in warnings:
            self.stdout.write(self.style.WARNING(f"Aviso: {warning}"))
        if failures:
            for failure in failures:
                self.stderr.write(self.style.ERROR(f"Falha: {failure}"))
            raise SystemExit(1)

        self.stdout.write(self.style.SUCCESS("Resultado: OK - configuracao BRy KMS pronta para teste de assinatura."))
