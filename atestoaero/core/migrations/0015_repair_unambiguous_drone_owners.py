from django.db import migrations


def repair_unambiguous_drone_owners(apps, schema_editor):
    Drone = apps.get_model("core", "Drone")
    FlightLog = apps.get_model("core", "FlightLog")

    for drone in Drone.objects.filter(owner__isnull=True):
        owner_ids = list(
            FlightLog.objects.filter(drone_id=drone.pk, created_by__isnull=False)
            .order_by()
            .values_list("created_by_id", flat=True)
            .distinct()[:2]
        )
        if len(owner_ids) == 1:
            drone.owner_id = owner_ids[0]
            drone.save(update_fields=["owner"])


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0014_drone_owner_flight_publication"),
    ]

    operations = [
        migrations.RunPython(repair_unambiguous_drone_owners, migrations.RunPython.noop),
    ]
