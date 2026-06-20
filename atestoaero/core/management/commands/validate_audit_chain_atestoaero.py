from django.core.management.base import BaseCommand

from atestoaero.core.regulatory import validate_audit_chain


class Command(BaseCommand):
    help = "Valida a cadeia imutavel de auditoria por previous_hash/event_hash."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=None, help="Quantidade maxima de eventos para validar.")
        parser.add_argument("--strict", action="store_true", help="Falha tambem em raiz legada com hash historico.")

    def handle(self, *args, **options):
        result = validate_audit_chain(limit=options["limit"], strict=options["strict"])
        self.stdout.write("AtestoAero audit chain validation")
        self.stdout.write("")
        self.stdout.write(f"Eventos avaliados: {result['checked']}")
        self.stdout.write(f"Ultimo hash: {result['last_hash'] or '-'}")

        for warning in result["warnings"]:
            self.stdout.write(
                self.style.WARNING(
                    f"[WARN] Evento {warning['event_id']} {warning['type']}: raiz legada preservada"
                )
            )

        if result["is_valid"]:
            suffix = f" ({len(result['warnings'])} avisos)" if result["warnings"] else ""
            self.stdout.write(self.style.SUCCESS(f"Resultado: OK - cadeia de auditoria integra{suffix}"))
            return

        for failure in result["failures"]:
            self.stderr.write(
                self.style.ERROR(
                    f"[FAIL] Evento {failure['event_id']} {failure['type']}: "
                    f"expected={failure['expected']} actual={failure['actual']}"
                )
            )
        self.stderr.write(self.style.ERROR(f"Resultado: FAIL ({len(result['failures'])} divergencias)"))
        raise SystemExit(1)
