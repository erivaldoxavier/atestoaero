from django.conf import settings
from django.core.management.base import BaseCommand

from atestoaero.core.signatures import SignatureError, _resolve_auth_token


class Command(BaseCommand):
    help = "Valida a autenticacao do provedor ICP-Brasil sem enviar PDF para assinatura."

    def handle(self, *args, **options):
        provider = getattr(settings, "SIGNATURE_PROVIDER", "stub")
        auth_mode = getattr(settings, "SIGNATURE_AUTH_MODE", "bearer_token")
        timeout = getattr(settings, "SIGNATURE_API_TIMEOUT", 45)

        self.stdout.write("AtestoAero ICP-Brasil token test")
        self.stdout.write(f"Provider: {provider}")
        self.stdout.write(f"Auth mode: {auth_mode}")

        if provider in {"stub", "demo", "stub-icp-brasil"}:
            self.stderr.write(self.style.ERROR("Resultado: FAIL - SIGNATURE_PROVIDER esta em modo stub/demo."))
            raise SystemExit(1)

        try:
            token, metadata = _resolve_auth_token(timeout)
        except SignatureError as exc:
            self.stderr.write(self.style.ERROR(f"Resultado: FAIL - {exc}"))
            raise SystemExit(1)

        if not token:
            self.stderr.write(self.style.ERROR("Resultado: FAIL - token vazio."))
            raise SystemExit(1)

        token_label = f"{token[:8]}...{token[-6:]}" if len(token) > 18 else "***"
        self.stdout.write(self.style.SUCCESS("Resultado: OK - token de acesso obtido."))
        self.stdout.write(f"Token: {token_label}")
        self.stdout.write(f"Metadata: {metadata}")
