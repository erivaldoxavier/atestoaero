import json
from urllib import error, request

from django.conf import settings
from django.core.management.base import BaseCommand

from atestoaero.core.signatures import SignatureError, _resolve_auth_token


class Command(BaseCommand):
    help = "Inspeciona inventario BRy KMS sem expor credenciais ou dados pessoais."

    def handle(self, *args, **options):
        base_url = getattr(settings, "SIGNATURE_KMS_API_BASE_URL", "").rstrip("/")
        timeout = getattr(settings, "SIGNATURE_API_TIMEOUT", 45)
        if not base_url:
            self.stderr.write(self.style.ERROR("Resultado: FAIL - SIGNATURE_KMS_API_BASE_URL vazio."))
            raise SystemExit(1)

        try:
            token, _metadata = _resolve_auth_token(timeout)
        except SignatureError as exc:
            self.stderr.write(self.style.ERROR(f"Resultado: FAIL - {exc}"))
            raise SystemExit(1)

        self.stdout.write("AtestoAero BRy KMS inventory")
        self.stdout.write(f"KMS API: {base_url}")
        compartments = self._get_json(base_url, "/compartimentos", token, timeout)
        keys = self._get_json(base_url, "/chaves", token, timeout)

        self._print_collection("Compartimentos", compartments)
        self._print_collection("Chaves/certificados", keys)

        if not compartments:
            self.stdout.write(
                self.style.WARNING(
                    "Aviso: nenhum compartimento KMS encontrado. Crie/ative um compartimento BRy KMS antes "
                    "de assinar via BRYKMS."
                )
            )
        if not keys:
            self.stdout.write(
                self.style.WARNING(
                    "Aviso: nenhuma chave/certificado KMS encontrado. Importe/emita um certificado no "
                    "compartimento antes da assinatura PAdES."
                )
            )
        else:
            self._inspect_configured_key(base_url, keys, token, timeout)

    def _get_json(self, base_url, path, token, timeout):
        req = request.Request(
            f"{base_url}{path}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )
        try:
            with request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            self.stderr.write(self.style.ERROR(f"{path}: HTTP {exc.code} {details}"))
            return []
        except error.URLError as exc:
            self.stderr.write(self.style.ERROR(f"{path}: falha de conexao {exc.reason}"))
            return []
        except json.JSONDecodeError:
            self.stderr.write(self.style.ERROR(f"{path}: resposta JSON invalida."))
            return []

    def _print_collection(self, label, payload):
        if not isinstance(payload, list):
            self.stdout.write(f"{label}: resposta nao listavel")
            return
        self.stdout.write(f"{label}: {len(payload)}")
        if not payload:
            return
        first = payload[0] if isinstance(payload[0], dict) else {}
        uuid = str(first.get("uuid", ""))
        fields = ", ".join(sorted(first.keys())[:12])
        self.stdout.write(f"{label} primeiro uuid: {uuid[:8]}..." if uuid else f"{label} primeiro uuid: -")
        self.stdout.write(f"{label} campos tecnicos: {fields or '-'}")

    def _inspect_configured_key(self, base_url, keys, token, timeout):
        configured_uuid = getattr(settings, "SIGNATURE_KMS_CERTIFICATE_UUID", "")
        first = keys[0] if isinstance(keys, list) and isinstance(keys[0], dict) else {}
        if configured_uuid and isinstance(keys, list):
            selected = next(
                (item for item in keys if isinstance(item, dict) and item.get("uuid") == configured_uuid),
                None,
            )
            if selected is None:
                self.stdout.write(
                    self.style.WARNING(
                        "Aviso: SIGNATURE_KMS_CERTIFICATE_UUID nao foi encontrado na lista de chaves retornada."
                    )
                )
            else:
                first = selected
        key_uuid = first.get("uuid")
        if not key_uuid:
            self.stdout.write(self.style.WARNING("Aviso: chave KMS selecionada nao retornou UUID."))
            return

        details = self._get_json(base_url, f"/chaves/{key_uuid}?estendido=true", token, timeout)
        if not isinstance(details, dict):
            self.stdout.write(self.style.WARNING("Aviso: detalhes estendidos da chave nao retornaram objeto JSON."))
            return

        identifier = details.get("identificador") or "-"
        algorithm = details.get("algoritmo") or "-"
        size = details.get("tamanho") or "-"
        certificate = details.get("certificado")
        issuance_protocol = details.get("protocoloEmissao")
        compartment = details.get("compartimento") if isinstance(details.get("compartimento"), dict) else {}
        compartment_status = compartment.get("status") or "-"
        compartment_type = compartment.get("tipo") or "-"

        self.stdout.write("Chave KMS detalhada:")
        self.stdout.write(f"- uuid: {str(key_uuid)[:8]}...")
        self.stdout.write(f"- identificador: {identifier}")
        self.stdout.write(f"- algoritmo/tamanho: {algorithm}/{size}")
        self.stdout.write(f"- compartimento: {compartment_status} ({compartment_type})")
        self.stdout.write(f"- protocolo de emissao: {'presente' if issuance_protocol else 'ausente'}")
        self.stdout.write(f"- certificado publico: {'presente' if certificate else 'ausente'}")

        if not certificate:
            self.stdout.write(
                self.style.WARNING(
                    "Aviso: a chave KMS existe, mas o certificado publico esta vazio. Finalize a emissao, "
                    "importacao ou vinculacao do certificado no BRy KMS antes de testar assinatura PDF/PAdES."
                )
            )
