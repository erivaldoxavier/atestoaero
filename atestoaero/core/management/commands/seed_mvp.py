from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

from atestoaero.core.models import Drone, PesticideLabel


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


class Command(BaseCommand):
    help = "Seed initial drones and soybean labels for the AtestoAero MVP."

    def handle(self, *args, **options):
        User = get_user_model()
        user, created = User.objects.update_or_create(
            username="demo@atestoaero.com.br",
            defaults={
                "email": "demo@atestoaero.com.br",
                "first_name": "Demo",
                "last_name": "AtestoAero",
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )
        user.set_password("Atesto@2026")
        user.save(update_fields=["password"])
        Drone.objects.update_or_create(
            serial_number="DJI-T40-DEMO-001",
            defaults={"nickname": "Agras T40 Demo", "model": "DJI Agras T40", "anac_registration": "ANAC-DEMO"},
        )
        Drone.objects.update_or_create(
            serial_number="DJI-T50-DEMO-001",
            defaults={"nickname": "Agras T50 Demo", "model": "DJI Agras T50", "anac_registration": "ANAC-DEMO"},
        )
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
        self.stdout.write(self.style.SUCCESS("Seed MVP concluido. Login demo@atestoaero.com.br / Atesto@2026"))
