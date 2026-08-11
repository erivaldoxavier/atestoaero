from django.db import migrations, models


DOCUMENT_TYPE_CHOICES = [
    ("cafir", "CAFir / Imóvel rural"),
    ("insurance", "Seguro"),
    ("anac_license", "Habilitação ANAC"),
    ("sipeagro_registration", "Registro MAPA / SIPEAGRO"),
    ("sarpas_authorization", "Autorização DECEA / SARPAS"),
    ("anatel_homologation", "Homologação ANATEL"),
    ("operator_certificate", "Certificado do operador"),
    ("drone_registration", "Registro do drone"),
    ("technical_responsibility", "Responsabilidade técnica"),
    ("other", "Outro"),
]


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0011_driftriskprediction"),
    ]

    operations = [
        migrations.AlterField(
            model_name="operatordocument",
            name="document_type",
            field=models.CharField(
                choices=DOCUMENT_TYPE_CHOICES,
                max_length=32,
                verbose_name="tipo de documento",
            ),
        ),
        migrations.AlterField(
            model_name="flightdocumentevidence",
            name="document_type",
            field=models.CharField(
                choices=DOCUMENT_TYPE_CHOICES,
                max_length=32,
                verbose_name="tipo de documento",
            ),
        ),
    ]
