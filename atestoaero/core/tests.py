from django.contrib.auth import get_user_model
from django.test import TestCase

from .forms import OperatorDocumentForm
from .models import OperatorDocument


class OperatorDocumentFormTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="operator-test")

    def document_data(self, **overrides):
        data = {
            "document_type": "anac_license",
            "title": "Habilitação ANAC",
            "identifier": "ANAC-001",
            "issuer": "ANAC",
            "issued_at": "2026-01-01",
            "expires_at": "2027-01-01",
            "notes": "",
        }
        data.update(overrides)
        return data

    def test_rejects_duplicate_identifier_for_same_owner_and_type(self):
        OperatorDocument.objects.create(
            owner=self.user,
            document_type="anac_license",
            title="Habilitação existente",
            identifier="ANAC-001",
        )

        form = OperatorDocumentForm(data=self.document_data(), owner=self.user)

        self.assertFalse(form.is_valid())
        self.assertIn("identifier", form.errors)

    def test_allows_editing_the_existing_document(self):
        document = OperatorDocument.objects.create(
            owner=self.user,
            document_type="anac_license",
            title="Habilitação existente",
            identifier="ANAC-001",
        )

        form = OperatorDocumentForm(
            data=self.document_data(title="Habilitação atualizada"),
            instance=document,
            owner=self.user,
        )

        self.assertTrue(form.is_valid(), form.errors)
