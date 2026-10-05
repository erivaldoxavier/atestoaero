from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def assign_unambiguous_drone_owners(apps, schema_editor):
    Drone = apps.get_model("core", "Drone")
    FlightLog = apps.get_model("core", "FlightLog")
    for drone in Drone.objects.filter(owner__isnull=True):
        owner_ids = list(
            FlightLog.objects.filter(drone_id=drone.pk, created_by__isnull=False)
            .values_list("created_by_id", flat=True)
            .distinct()[:2]
        )
        if len(owner_ids) == 1:
            drone.owner_id = owner_ids[0]
            drone.save(update_fields=["owner"])


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("core", "0013_deduplicate_operator_documents"),
    ]

    operations = [
        migrations.AddField(
            model_name="drone",
            name="owner",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="drones",
                to=settings.AUTH_USER_MODEL,
                verbose_name="responsável",
            ),
        ),
        migrations.AddField(
            model_name="flightlog",
            name="public_status",
            field=models.CharField(
                choices=[("private", "Privado"), ("published", "Publicado"), ("revoked", "Revogado")],
                default="private",
                max_length=16,
                verbose_name="status da consulta pública",
            ),
        ),
        migrations.AddField(
            model_name="flightlog",
            name="published_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="publicado em"),
        ),
        migrations.AddField(
            model_name="flightlog",
            name="public_expires_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="consulta pública expira em"),
        ),
        migrations.RunPython(assign_unambiguous_drone_owners, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="flightlog",
            constraint=models.CheckConstraint(
                condition=(
                    ~models.Q(public_status="published")
                    | (models.Q(published_at__isnull=False) & models.Q(public_expires_at__isnull=False))
                ),
                name="published_flight_requires_window",
            ),
        ),
    ]
