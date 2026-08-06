from django.core.management.base import BaseCommand

from atestoaero.core.models import AuditEvent, Certificate, FlightLog, TelemetryPoint
from atestoaero.core.services import certificate_integrity


class Command(BaseCommand):
    help = "Valida um ambiente restaurado a partir de backup PostgreSQL + MinIO."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=25, help="Quantidade maxima de certificados para validar.")

    def handle(self, *args, **options):
        limit = options["limit"]
        failures = 0

        flight_count = FlightLog.objects.count()
        certificate_count = Certificate.objects.count()
        point_count = TelemetryPoint.objects.count()
        audit_count = AuditEvent.objects.count()

        self.stdout.write("AtestoAero restore validation")
        self.stdout.write("")
        self.stdout.write(f"Voos restaurados: {flight_count}")
        self.stdout.write(f"Certificados restaurados: {certificate_count}")
        self.stdout.write(f"Pontos de telemetria restaurados: {point_count}")
        self.stdout.write(f"Eventos de auditoria restaurados: {audit_count}")
        self.stdout.write("")

        if flight_count == 0:
            self.stderr.write(self.style.ERROR("[FAIL] Nenhum voo restaurado."))
            failures += 1
        if certificate_count == 0:
            self.stderr.write(self.style.ERROR("[FAIL] Nenhum certificado restaurado."))
            failures += 1
        if audit_count == 0:
            self.stderr.write(self.style.ERROR("[FAIL] Nenhum evento de auditoria restaurado."))
            failures += 1

        certificates = Certificate.objects.select_related(
            "flight_log",
            "flight_log__drone",
            "flight_log__pesticide_label",
            "flight_log__compliance_check",
        ).order_by("-created_at")[:limit]

        checked = 0
        legacy_warnings = 0
        for certificate in certificates:
            checked += 1
            try:
                integrity = certificate_integrity(certificate)
            except Exception as exc:
                self.stderr.write(
                    self.style.ERROR(
                        f"[FAIL] {certificate.flight_log.verification_id}: erro ao validar PDF/hash: {exc}"
                    )
                )
                failures += 1
                continue

            if integrity["is_valid"]:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"[OK]   {certificate.flight_log.verification_id}: dados e PDF integros"
                    )
                )
            elif integrity["pdf_hash_ok"] and not certificate.data_payload:
                legacy_warnings += 1
                self.stdout.write(
                    self.style.WARNING(
                        "[WARN] "
                        f"{certificate.flight_log.verification_id}: PDF integro, mas dados sao legado pre-snapshot"
                    )
                )
            else:
                self.stderr.write(
                    self.style.ERROR(
                        f"[FAIL] {certificate.flight_log.verification_id}: data_hash_ok={integrity['data_hash_ok']} pdf_hash_ok={integrity['pdf_hash_ok']}"
                    )
                )
                failures += 1

        if checked == 0:
            self.stderr.write(self.style.ERROR("[FAIL] Nenhum certificado avaliado."))
            failures += 1

        self.stdout.write("")
        if failures:
            self.stderr.write(self.style.ERROR(f"Resultado restore-test: FAIL ({failures} falhas)"))
            raise SystemExit(1)

        if legacy_warnings:
            self.stdout.write(
                self.style.WARNING(
                    f"Resultado restore-test: OK com {legacy_warnings} alerta(s) de atestado legado pre-snapshot"
                )
            )
            return

        self.stdout.write(self.style.SUCCESS(f"Resultado restore-test: OK ({checked} certificados avaliados)"))
