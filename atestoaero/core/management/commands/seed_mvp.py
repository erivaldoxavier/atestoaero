import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

from atestoaero.core.models import Drone, OperatorDocument, PesticideLabel


LABELS = [
    ("Roundup Original DI", "glifosato"),
    ("Zapp QI 620", "glifosato potassico"),
    ("Select 240 EC", "cletodim"),
    ("Verdict R", "haloxifope-p-metilico"),
    ("Poquer", "cletodim"),
    ("Flex", "fomesafem"),
    ("Classic", "clorimurom-etilico"),
    ("Spider 840 WG", "diclosulam"),
    ("Boral 500 SC", "sulfentrazona"),
    ("Dual Gold", "s-metolacloro"),
    ("Authority", "sulfentrazona"),
    ("Fox Xpro", "bixafem + protioconazol + trifloxistrobina"),
    ("Orkestra SC", "fluxapiroxade + piraclostrobina"),
    ("Elatus", "azoxistrobina + benzovindiflupir"),
    ("Aproach Prima", "picoxistrobina + ciproconazol"),
    ("Nomolt 150", "teflubenzurom"),
    ("Engeo Pleno S", "tiametoxam + lambda-cialotrina"),
    ("Galil SC", "imidacloprido + bifentrina"),
    ("Connect", "imidacloprido + beta-ciflutrina"),
    ("Pirate", "clorfenapir"),
]

LABEL_DETAILS = {
    "Engeo Pleno S": {
        "registration_number": "06105",
        "application_method": "Pulverização foliar terrestre/aérea",
        "dose_min": "0.120",
        "dose_max": "0.250",
        "dose_unit": "L/ha",
        "min_wind_speed_kmh": 3,
        "max_wind_speed_kmh": 18,
        "max_temperature_c": 30,
        "min_relative_humidity_pct": 55,
        "source_system": "mapa_agrofit",
        "source_url": "https://agrofit.agricultura.gov.br/agrofit_cons/principal_agrofit_cons",
        "source": "MAPA/AGROFIT - pré-cadastro para revisão manual contra bula oficial antes de uso jurídico.",
        "manual_review_status": "pending",
        "manual_review_notes": (
            "Exemplo inicial de inseticida para soja. Dose e condições climáticas informadas a partir de "
            "levantamento preliminar; conferir alvo, tecnologia de aplicação, volume de calda e restrições "
            "na bula oficial/AGROFIT antes de aprovar."
        ),
    },
    "Fox Xpro": {
        "registration_number": "24117",
        "application_method": "Pulverização foliar terrestre/aérea",
        "dose_min": "0.500",
        "dose_max": "0.500",
        "dose_unit": "L/ha",
        "min_wind_speed_kmh": 3,
        "max_wind_speed_kmh": 10,
        "max_temperature_c": 30,
        "min_relative_humidity_pct": 55,
        "source_system": "mapa_agrofit",
        "source_url": "https://agrofit.agricultura.gov.br/agrofit_cons/principal_agrofit_cons",
        "source": "MAPA/AGROFIT - pré-cadastro para revisão manual contra bula oficial antes de uso jurídico.",
        "manual_review_status": "pending",
        "manual_review_notes": (
            "Exemplo inicial de fungicida para soja. Dose e condições climáticas informadas a partir de "
            "levantamento preliminar; conferir associação com óleo/adjuvante, tecnologia de aplicação, "
            "volume de calda e restrições na bula oficial/AGROFIT antes de aprovar."
        ),
    },
}

DEMO_DOCUMENTS = [
    ("cafir", "CAFir demonstrativo - Fazenda Cristalina", "CAFIR-DEMO-001", "Receita Federal"),
    ("insurance", "Seguro operacional demonstrativo", "SEG-DEMO-2026", "Seguradora Demo"),
    ("anac_license", "Habilitação ANAC demonstrativa", "ANAC-PILOTO-DEMO", "ANAC"),
    ("drone_registration", "Registro demonstrativo DJI Agras T40", "ANAC-DEMO", "ANAC"),
    ("sipeagro_registration", "Registro MAPA/SIPEAGRO demonstrativo", "SIPEAGRO-DEMO", "MAPA"),
    ("sarpas_authorization", "Autorização DECEA/SARPAS demonstrativa", "SARPAS-DEMO", "DECEA"),
    ("anatel_homologation", "Homologação ANATEL demonstrativa", "ANATEL-DEMO", "ANATEL"),
    ("operator_certificate", "Capacitação de aplicador aeroagrícola ARP", "CURSO-DEMO-ARP", "Entidade credenciada demo"),
    ("technical_responsibility", "Responsabilidade técnica demonstrativa", "RT-DEMO-001", "Responsável técnico demo"),
]


class Command(BaseCommand):
    help = "Seed initial drones and soybean labels for the AtestoAero MVP. Demo user is opt-in only."

    def add_arguments(self, parser):
        parser.add_argument(
            "--demo-user",
            action="store_true",
            help="Cria/atualiza o usuário demo comum (sem staff/superuser). Exige ATESTOAERO_DEMO_PASSWORD.",
        )

    def handle(self, *args, **options):
        user = self._demo_user() if options["demo_user"] else None
        if user is not None:
            self._seed_demo_assets(user)
        self._seed_labels()
        if user is not None:
            self._seed_demo_documents(user)
            self.stdout.write(self.style.SUCCESS("Seed MVP concluído com usuário demo comum, sem acesso ao Admin."))
        else:
            self.stdout.write(self.style.SUCCESS("Seed MVP concluído sem usuário demo. Use --demo-user apenas em ambiente local/demo."))

    def _demo_user(self):
        if not settings.DEBUG and os.environ.get("ATESTOAERO_ALLOW_DEMO_SEED", "").lower() not in {"1", "true", "yes", "on"}:
            raise CommandError(
                "Seed demo bloqueado fora de DEBUG. Defina ATESTOAERO_ALLOW_DEMO_SEED=true apenas em ambiente de demonstração isolado."
            )
        password = os.environ.get("ATESTOAERO_DEMO_PASSWORD", "")
        if len(password) < 12:
            raise CommandError("Defina ATESTOAERO_DEMO_PASSWORD com pelo menos 12 caracteres para criar o usuário demo.")
        User = get_user_model()
        user, _ = User.objects.update_or_create(
            username="demo@atestoaero.com.br",
            defaults={
                "email": "demo@atestoaero.com.br",
                "first_name": "Demo",
                "last_name": "AtestoAero",
                "is_staff": False,
                "is_superuser": False,
                "is_active": True,
            },
        )
        user.set_password(password)
        user.save(update_fields=["password", "is_staff", "is_superuser", "is_active"])
        return user

    def _seed_demo_assets(self, user):
        Drone.objects.update_or_create(
            serial_number="DJI-T40-DEMO-001",
            defaults={
                "owner": user,
                "nickname": "Agras T40 Demo",
                "model": "DJI Agras T40",
                "anac_registration": "ANAC-DEMO",
            },
        )
        Drone.objects.update_or_create(
            serial_number="DJI-T50-DEMO-001",
            defaults={
                "owner": user,
                "nickname": "Agras T50 Demo",
                "model": "DJI Agras T50",
                "anac_registration": "ANAC-DEMO",
            },
        )

    def _seed_labels(self):
        for name, ingredient in LABELS:
            defaults = {
                "active_ingredient": ingredient,
                "min_wind_speed_kmh": 3,
                "max_wind_speed_kmh": 10,
                "max_temperature_c": 30,
                "min_relative_humidity_pct": 55,
                "water_body_buffer_m": 250,
                "source_system": "mapa_agrofit",
                "source": "MAPA/AGROFIT - cadastro inicial pendente de revisão manual.",
                "manual_review_status": "pending",
                "active": True,
            }
            defaults.update(LABEL_DETAILS.get(name, {}))
            PesticideLabel.objects.update_or_create(
                name=name,
                crop="soja",
                defaults=defaults,
            )

    def _seed_demo_documents(self, user):
        today = timezone.localdate()
        for document_type, title, identifier, issuer in DEMO_DOCUMENTS:
            OperatorDocument.objects.update_or_create(
                owner=user,
                document_type=document_type,
                identifier=identifier,
                defaults={
                    "title": title,
                    "issuer": issuer,
                    "issued_at": today - timedelta(days=30),
                    "expires_at": today + timedelta(days=365),
                    "notes": "Documento demonstrativo criado pelo seed MVP para apresentações institucionais.",
                },
            )
