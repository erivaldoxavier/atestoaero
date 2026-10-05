import json
import uuid
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone


class Command(BaseCommand):
    help = "Diagnostico operacional do AtestoAero para deploy, fila, storage e backups."

    def add_arguments(self, parser):
        parser.add_argument("--deep", action="store_true", help="Executa testes ativos de escrita/leitura e worker.")

    def handle(self, *args, **options):
        self.failed = 0
        self.warned = 0
        self.deep = options["deep"]

        self.stdout.write("AtestoAero healthcheck")
        self.stdout.write(f"Horário: {timezone.now().isoformat()}")
        self.stdout.write("")

        self._check_database()
        self._check_migrations()
        self._check_settings()
        self._check_storage()
        self._check_django_q()
        self._check_backups()
        self._check_signature()
        self._check_audit_chain()

        self.stdout.write("")
        if self.failed:
            self.stdout.write(self.style.ERROR(f"Resultado: FAIL ({self.failed} falhas, {self.warned} avisos)"))
            raise SystemExit(1)
        if self.warned:
            self.stdout.write(self.style.WARNING(f"Resultado: WARN ({self.warned} avisos)"))
            return
        self.stdout.write(self.style.SUCCESS("Resultado: OK"))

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

    def _check_database(self):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            self.ok("PostgreSQL conectado", connection.settings_dict.get("HOST") or "default")
        except Exception as exc:
            self.fail("PostgreSQL conectado", str(exc))

    def _check_migrations(self):
        try:
            executor = MigrationExecutor(connection)
            plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
            if plan:
                self.fail("Migrations aplicadas", f"{len(plan)} migrations pendentes")
            else:
                self.ok("Migrations aplicadas")
        except Exception as exc:
            self.fail("Migrations aplicadas", str(exc))

    def _check_settings(self):
        if settings.DEBUG:
            self.warn("DEBUG", "DEBUG=true; adequado para local, nao para VPS")
        else:
            self.ok("DEBUG", "false")

        if settings.SECRET_KEY.startswith("dev-atestoaero-demo"):
            self.warn("SECRET_KEY", "valor de desenvolvimento")
        else:
            self.ok("SECRET_KEY", "configurada")

        if settings.ALLOWED_HOSTS and "*" not in settings.ALLOWED_HOSTS:
            self.ok("ALLOWED_HOSTS", ", ".join(settings.ALLOWED_HOSTS))
        else:
            self.fail("ALLOWED_HOSTS", "configure hosts explicitos")

        if settings.CSRF_TRUSTED_ORIGINS:
            self.ok("CSRF_TRUSTED_ORIGINS", ", ".join(settings.CSRF_TRUSTED_ORIGINS))
        else:
            self.fail("CSRF_TRUSTED_ORIGINS", "vazio")

        public_base = getattr(settings, "ATESTOAERO_PUBLIC_BASE_URL", "")
        if public_base:
            self.ok("ATESTOAERO_PUBLIC_BASE_URL", public_base)
        else:
            self.fail("ATESTOAERO_PUBLIC_BASE_URL", "vazio")

        if not settings.DEBUG:
            if settings.SESSION_COOKIE_SECURE and settings.CSRF_COOKIE_SECURE:
                self.ok("Cookies seguros", "SESSION_COOKIE_SECURE/CSRF_COOKIE_SECURE")
            else:
                self.warn("Cookies seguros", "ative SESSION_COOKIE_SECURE e CSRF_COOKIE_SECURE em HTTPS")

        if getattr(settings, "USE_S3", False):
            if getattr(settings, "AWS_QUERYSTRING_AUTH", False):
                self.ok("URLs do storage", "assinadas")
            else:
                self.fail("URLs do storage", "AWS_QUERYSTRING_AUTH deve permanecer ativo")
            if getattr(settings, "AWS_S3_CUSTOM_DOMAIN", None):
                self.warn("Domínio direto do storage", "prefira downloads autenticados pela aplicação")

    def _check_storage(self):
        if not getattr(settings, "USE_S3", False):
            self.warn("MinIO/S3", "USE_S3=false; usando storage local")
            return

        bucket = getattr(settings, "AWS_STORAGE_BUCKET_NAME", "")
        endpoint = getattr(settings, "AWS_S3_ENDPOINT_URL", "")
        self.ok("MinIO/S3 configurado", f"{bucket} @ {endpoint}")

        try:
            import boto3
            from botocore.exceptions import ClientError

            client = boto3.client(
                "s3",
                endpoint_url=endpoint,
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=getattr(settings, "AWS_S3_REGION_NAME", "us-east-1"),
            )
            client.head_bucket(Bucket=bucket)
            self.ok("Bucket acessivel", bucket)

            versioning = client.get_bucket_versioning(Bucket=bucket).get("Status")
            if versioning == "Enabled":
                self.ok("Bucket versionado", bucket)
            else:
                self.warn("Bucket versionado", f"status={versioning or 'ausente'}")

            try:
                policy = json.loads(client.get_bucket_policy(Bucket=bucket).get("Policy", "{}"))
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "")
                if code in {"NoSuchBucketPolicy", "NoSuchPolicy"}:
                    self.ok("Bucket privado", "sem política pública")
                else:
                    raise
            else:
                public_allow = False
                for statement in policy.get("Statement", []):
                    principal = statement.get("Principal")
                    is_public_principal = principal == "*" or (
                        isinstance(principal, dict) and "*" in principal.values()
                    )
                    if statement.get("Effect") == "Allow" and is_public_principal:
                        public_allow = True
                        break
                if public_allow:
                    self.fail("Bucket privado", "política anônima detectada")
                else:
                    self.ok("Bucket privado", "sem acesso anônimo")
        except Exception as exc:
            self.fail("Bucket acessivel", str(exc))

        if self.deep:
            name = f"healthcheck/{uuid.uuid4()}.txt"
            try:
                default_storage.save(name, ContentFile(b"atestoaero-healthcheck"))
                with default_storage.open(name, "rb") as handle:
                    content = handle.read()
                if content == b"atestoaero-healthcheck":
                    self.ok("Storage escrita/leitura", name)
                else:
                    self.fail("Storage escrita/leitura", "conteudo divergente")
                default_storage.delete(name)
            except Exception as exc:
                self.fail("Storage escrita/leitura", str(exc))

    def _check_django_q(self):
        try:
            from django_q.models import OrmQ, Task
        except Exception as exc:
            self.fail("Django-Q import", str(exc))
            return

        try:
            pending = OrmQ.objects.count()
            latest_success = Task.objects.filter(success=True).order_by("-stopped").first()
            self.ok("Django-Q ORM broker", f"{pending} tarefas pendentes")
            if latest_success:
                self.ok("Django-Q ultima tarefa OK", latest_success.stopped.isoformat())
            else:
                self.warn("Django-Q ultima tarefa OK", "nenhuma tarefa concluida registrada")
        except Exception as exc:
            self.fail("Django-Q ORM broker", str(exc))
            return

        if self.deep:
            try:
                from django_q.tasks import async_task, result

                task_id = async_task("atestoaero.core.tasks.healthcheck_ping")
                task_result = result(task_id, 15000)
                if task_result == "pong":
                    self.ok("Django-Q worker ativo", task_id)
                else:
                    self.fail("Django-Q worker ativo", f"resultado={task_result!r}")
            except Exception as exc:
                self.fail("Django-Q worker ativo", str(exc))

    def _check_backups(self):
        backup_root = Path("/backups")
        if not backup_root.exists():
            backup_root = settings.BASE_DIR / "backups"

        if not backup_root.exists():
            self.warn("Backups", "pasta /backups ou ./backups nao encontrada")
            return

        self.ok("Pasta de backups", str(backup_root))
        self._latest_backup(backup_root / "postgres", "Ultimo backup PostgreSQL", "atestoaero.dump")
        self._latest_backup(backup_root / "minio", "Ultimo backup MinIO", "manifest.txt")

    def _latest_backup(self, folder, label, expected_file):
        if not folder.exists():
            self.warn(label, f"{folder} nao existe")
            return
        snapshots = sorted([item for item in folder.iterdir() if item.is_dir()], reverse=True)
        if not snapshots:
            self.warn(label, "nenhum snapshot encontrado")
            return
        latest = snapshots[0]
        if (latest / expected_file).exists():
            self.ok(label, latest.name)
        else:
            self.warn(label, f"{latest.name} sem {expected_file}")

    def _check_signature(self):
        provider = getattr(settings, "SIGNATURE_PROVIDER", "")
        if not provider:
            self.fail("Assinatura digital", "SIGNATURE_PROVIDER vazio")
            return
        if provider == "stub":
            self.warn("Assinatura digital", "stub local; homologar ICP-Brasil para producao")
            return
        if not getattr(settings, "SIGNATURE_API_URL", ""):
            self.fail("Assinatura digital", "SIGNATURE_API_URL ausente")
            return
        auth_mode = getattr(settings, "SIGNATURE_AUTH_MODE", "bearer_token")
        if auth_mode == "oauth_client_credentials":
            required = [
                getattr(settings, "SIGNATURE_OAUTH_TOKEN_URL", ""),
                getattr(settings, "SIGNATURE_OAUTH_CLIENT_ID", ""),
                getattr(settings, "SIGNATURE_OAUTH_CLIENT_SECRET", ""),
            ]
            if all(required):
                self.ok("Assinatura digital", f"{provider} via OAuth client_credentials")
            else:
                self.fail("Assinatura digital", "OAuth incompleto: token URL/client_id/client_secret")
            self._check_kms_signature_settings(provider)
            return
        if getattr(settings, "SIGNATURE_API_TOKEN", ""):
            self.ok("Assinatura digital", f"{provider} via token")
        else:
            self.fail("Assinatura digital", "SIGNATURE_API_TOKEN ausente")

    def _check_kms_signature_settings(self, provider):
        if provider != "bry":
            return
        endpoint = getattr(settings, "SIGNATURE_API_URL", "")
        headers = getattr(settings, "SIGNATURE_API_EXTRA_HEADERS", "")
        if "kms_type" in headers or "/kms/" in endpoint:
            certificate_uuid = getattr(settings, "SIGNATURE_KMS_CERTIFICATE_UUID", "")
            has_credential = any(
                [
                    getattr(settings, "SIGNATURE_KMS_PIN", ""),
                    getattr(settings, "SIGNATURE_KMS_PIN_BASE64", ""),
                    getattr(settings, "SIGNATURE_KMS_TOKEN", ""),
                ]
            )
            if certificate_uuid and has_credential:
                self.ok("BRy KMS", "UUID do certificado e credencial KMS configurados")
            else:
                self.warn("BRy KMS", "faltam UUID do certificado e/ou PIN/token KMS")

    def _check_audit_chain(self):
        try:
            from atestoaero.core.regulatory import validate_audit_chain

            result = validate_audit_chain()
        except Exception as exc:
            self.fail("Cadeia de auditoria", str(exc))
            return

        if result["is_valid"]:
            if result.get("warnings"):
                self.warn("Cadeia de auditoria", f"{result['checked']} eventos; {len(result['warnings'])} raiz legada")
            else:
                self.ok("Cadeia de auditoria", f"{result['checked']} eventos")
        else:
            self.fail("Cadeia de auditoria", f"{len(result['failures'])} divergencias")
