import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.core.serializers.json import DjangoJSONEncoder

from atestoaero.core.models import FlightLog
from atestoaero.core.regulatory import regulatory_report_payload


class Command(BaseCommand):
    help = "Exporta pacote regulatorio JSON de um atestado/voo para auditoria institucional."

    def add_arguments(self, parser):
        parser.add_argument("verification_id", help="UUID publico do atestado.")
        parser.add_argument("--output", default="", help="Arquivo JSON de destino.")

    def handle(self, *args, **options):
        flight = FlightLog.objects.select_related(
            "created_by",
            "drone",
            "pesticide_label",
            "compliance_check",
            "certificate",
        ).prefetch_related("document_evidence", "telemetry_points").get(
            verification_id=options["verification_id"]
        )
        payload = regulatory_report_payload(flight)
        output = options["output"] or f"exports/regulatory/atestoaero-{flight.verification_id}.json"
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(payload, cls=DjangoJSONEncoder, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self.stdout.write(self.style.SUCCESS(f"Pacote regulatorio exportado: {output_path}"))
