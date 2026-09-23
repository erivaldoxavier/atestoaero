from django.db import migrations, models
from django.db.models import Count


def deduplicate_operator_documents(apps, schema_editor):
    OperatorDocument = apps.get_model("core", "OperatorDocument")
    FlightDocumentEvidence = apps.get_model("core", "FlightDocumentEvidence")

    OperatorDocument.objects.filter(
        document_type="anac_license",
        identifier="QA-ANAC-001",
    ).delete()

    duplicate_groups = (
        OperatorDocument.objects.exclude(identifier="")
        .values("owner_id", "document_type", "identifier")
        .annotate(total=Count("id"))
        .filter(total__gt=1)
    )
    for group in duplicate_groups:
        documents = OperatorDocument.objects.filter(
            owner_id=group["owner_id"],
            document_type=group["document_type"],
            identifier=group["identifier"],
        ).order_by("-updated_at", "-id")
        keeper = documents.first()
        duplicate_ids = list(documents.exclude(pk=keeper.pk).values_list("pk", flat=True))
        FlightDocumentEvidence.objects.filter(operator_document_id__in=duplicate_ids).update(
            operator_document_id=keeper.pk
        )
        OperatorDocument.objects.filter(pk__in=duplicate_ids).delete()


class Migration(migrations.Migration):
    atomic = False

    dependencies = [
        ("core", "0012_expand_operator_document_regulatory_types"),
    ]

    operations = [
        migrations.RunPython(deduplicate_operator_documents, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="operatordocument",
            constraint=models.UniqueConstraint(
                fields=("owner", "document_type", "identifier"),
                condition=~models.Q(identifier=""),
                name="uniq_operator_doc_owner_type_id",
            ),
        ),
    ]
