from datetime import timedelta
import os
import tempfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import FlightLogForm, OperatorDocumentForm
from .models import Certificate, Drone, FlightDocumentEvidence, FlightLog, OperatorDocument, PesticideLabel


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


class SaaSSecurityTestCase(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(
            MEDIA_ROOT=self.media_dir.name,
            PUBLIC_LINK_TTL_DAYS=90,
            SECURE_SSL_REDIRECT=False,
        )
        self.media_override.enable()
        User = get_user_model()
        self.owner = User.objects.create_user(username="owner", password="test-password")
        self.other = User.objects.create_user(username="other", password="test-password")
        self.staff = User.objects.create_user(username="staff", password="test-password", is_staff=True)
        self.owner_drone = Drone.objects.create(
            owner=self.owner,
            nickname="Drone do titular",
            model="DJI Agras T40",
            serial_number="OWNER-SERIAL-SECRET",
            anac_registration="ANAC-OWNER-SECRET",
        )
        self.other_drone = Drone.objects.create(
            owner=self.other,
            nickname="Drone de outro operador",
            model="DJI Agras T50",
            serial_number="OTHER-SERIAL-SECRET",
        )
        self.label = PesticideLabel.objects.create(name="Produto sigiloso", crop="soja")

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def create_flight(self, owner=None, drone=None, **overrides):
        values = {
            "created_by": owner or self.owner,
            "drone": drone or self.owner_drone,
            "pesticide_label": self.label,
            "operator_name": "Operador Sigiloso",
            "farm_name": "Fazenda Sigilosa",
            "field_name": "Talhao Sigiloso",
            "crop": "soja",
            "treated_area_ha": "12.50",
            "activity_type": "pesticide",
            "original_file": SimpleUploadedFile("telemetria.csv", b"timestamp,latitude,longitude\n"),
            "original_sha256": "a" * 64,
            "wind_speed_kmh": "5.00",
            "temperature_c": "26.00",
            "relative_humidity_pct": "65.00",
            "water_body_distance_m": 300,
            "status": "processed",
            "conformity_status": "green",
            "extracted_summary": {"source_format": "CSV", "latitude": "-15.0000000"},
        }
        values.update(overrides)
        return FlightLog.objects.create(**values)

    def add_certificate(self, flight):
        certificate = Certificate.objects.create(
            flight_log=flight,
            data_sha256="b" * 64,
            pdf_sha256="c" * 64,
            signature_provider="bry",
            signature_protocol="BRY-PROTOCOL-001",
            signature_status="signed",
        )
        certificate.pdf.save("certificate.pdf", ContentFile(b"%PDF-1.4 private certificate"), save=True)
        return certificate


class TenantIsolationTests(SaaSSecurityTestCase):
    def test_flight_form_lists_only_owner_drones(self):
        form = FlightLogForm(owner=self.owner)

        self.assertQuerySetEqual(form.fields["drone"].queryset, [self.owner_drone])

    def test_staff_flight_form_lists_only_own_drones(self):
        form = FlightLogForm(owner=self.staff)

        self.assertQuerySetEqual(form.fields["drone"].queryset, [])

    def test_superuser_flight_form_can_list_all_drones(self):
        admin = get_user_model().objects.create_superuser(username="platform-admin")
        form = FlightLogForm(owner=admin)

        self.assertSetEqual(set(form.fields["drone"].queryset), {self.owner_drone, self.other_drone})

    def test_staff_dashboard_hides_other_operator_flight(self):
        other_flight = self.create_flight(owner=self.other, drone=self.other_drone, farm_name="Fazenda Restrita")
        self.client.force_login(self.staff)

        dashboard = self.client.get(reverse("dashboard"))
        detail = self.client.get(reverse("flight_detail", args=[other_flight.verification_id]))

        self.assertNotContains(dashboard, other_flight.farm_name)
        self.assertEqual(detail.status_code, 404)

    def test_model_validation_rejects_cross_operator_drone(self):
        flight = self.create_flight(drone=self.other_drone)

        with self.assertRaises(ValidationError):
            flight.full_clean()

    def test_dashboard_and_detail_hide_other_operator_flight(self):
        own_flight = self.create_flight()
        other_flight = self.create_flight(
            owner=self.other,
            drone=self.other_drone,
            farm_name="Fazenda de Outro Operador",
        )
        self.client.force_login(self.owner)

        dashboard = self.client.get(reverse("dashboard"))
        forbidden_detail = self.client.get(reverse("flight_detail", args=[other_flight.verification_id]))

        self.assertContains(dashboard, own_flight.farm_name)
        self.assertNotContains(dashboard, other_flight.farm_name)
        self.assertEqual(forbidden_detail.status_code, 404)

    def test_malicious_upload_cannot_select_another_operator_drone(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("upload"),
            data={
                "drone": self.other_drone.pk,
                "pesticide_label": self.label.pk,
                "operator_name": "Operador",
                "farm_name": "Fazenda",
                "crop": "soja",
                "treated_area_ha": "1.00",
                "activity_type": "pesticide",
                "application_type": "foliar",
                "product_class": "fungicide",
                "applied_volume_l": "1.00",
                "applied_dose": "1.000",
                "dose_unit": "L/ha",
                "flight_height_m": "4.00",
                "wind_speed_kmh": "5.00",
                "wind_direction_deg": "90",
                "temperature_c": "25.00",
                "relative_humidity_pct": "65.00",
                "water_body_distance_m": "300",
                "nozzle_model": "Bico A",
                "original_file": SimpleUploadedFile("cross.csv", b"timestamp,latitude,longitude\n"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("drone", response.context["form"].errors)
        self.assertFalse(FlightLog.objects.filter(farm_name="Fazenda").exists())

    def test_operator_document_download_requires_ownership(self):
        document = OperatorDocument.objects.create(
            owner=self.owner,
            document_type="anac_license",
            title="Documento privado",
        )
        document.file.save("documento-privado.txt", ContentFile(b"private"), save=True)
        url = reverse("document_download", args=[document.pk])

        anonymous = self.client.get(url)
        self.client.force_login(self.other)
        other = self.client.get(url)
        self.client.force_login(self.owner)
        owner = self.client.get(url)

        self.assertEqual(anonymous.status_code, 302)
        self.assertEqual(other.status_code, 404)
        self.assertEqual(owner.status_code, 200)


class PublicVerificationTests(SaaSSecurityTestCase):
    def setUp(self):
        super().setUp()
        self.flight = self.create_flight()
        self.certificate = self.add_certificate(self.flight)
        FlightDocumentEvidence.objects.create(
            flight_log=self.flight,
            document_type="anac_license",
            title="Documento sigiloso",
            identifier="DOCUMENT-ID-SECRET",
            issuer="Emissor sigiloso",
            file_sha256="d" * 64,
            status="valid",
            required=True,
            operation_date=timezone.localdate(),
        )

    def test_private_flight_is_not_available_publicly(self):
        response = self.client.get(reverse("verify", args=[self.flight.verification_id]))

        self.assertEqual(response.status_code, 404)

    def test_owner_can_publish_with_expiration(self):
        self.client.force_login(self.owner)

        response = self.client.post(reverse("publish_flight", args=[self.flight.verification_id]))

        self.assertRedirects(response, reverse("flight_detail", args=[self.flight.verification_id]))
        self.flight.refresh_from_db()
        self.assertEqual(self.flight.public_status, "published")
        self.assertTrue(self.flight.is_publicly_available)
        self.assertGreater(self.flight.public_expires_at, timezone.now() + timedelta(days=89))

    def test_other_operator_cannot_publish(self):
        self.client.force_login(self.other)

        response = self.client.post(reverse("publish_flight", args=[self.flight.verification_id]))

        self.assertEqual(response.status_code, 404)
        self.flight.refresh_from_db()
        self.assertEqual(self.flight.public_status, "private")

    def test_public_page_uses_positive_field_list(self):
        self.flight.public_status = "published"
        self.flight.published_at = timezone.now()
        self.flight.public_expires_at = timezone.now() + timedelta(days=1)
        self.flight.save(update_fields=["public_status", "published_at", "public_expires_at"])

        response = self.client.get(reverse("verify", args=[self.flight.verification_id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, str(self.flight.verification_id))
        self.assertContains(response, self.flight.drone.model)
        for secret in [
            "Operador Sigiloso",
            "Fazenda Sigilosa",
            "Talhao Sigiloso",
            "OWNER-SERIAL-SECRET",
            "ANAC-OWNER-SECRET",
            "Produto sigiloso",
            "DOCUMENT-ID-SECRET",
            "Emissor sigiloso",
            "-15.0000000",
        ]:
            self.assertNotContains(response, secret)

    def test_expired_or_revoked_flight_is_not_public(self):
        self.flight.public_status = "published"
        self.flight.published_at = timezone.now() - timedelta(days=2)
        self.flight.public_expires_at = timezone.now() - timedelta(seconds=1)
        self.flight.save(update_fields=["public_status", "published_at", "public_expires_at"])
        self.assertEqual(self.client.get(reverse("verify", args=[self.flight.verification_id])).status_code, 404)

        self.flight.public_status = "revoked"
        self.flight.public_expires_at = None
        self.flight.save(update_fields=["public_status", "public_expires_at"])
        self.assertEqual(self.client.get(reverse("verify", args=[self.flight.verification_id])).status_code, 404)

    def test_revoke_endpoint_immediately_removes_public_access(self):
        self.flight.public_status = "published"
        self.flight.published_at = timezone.now()
        self.flight.public_expires_at = timezone.now() + timedelta(days=1)
        self.flight.save(update_fields=["public_status", "published_at", "public_expires_at"])
        self.client.force_login(self.owner)

        response = self.client.post(reverse("revoke_flight", args=[self.flight.verification_id]))

        self.assertRedirects(response, reverse("flight_detail", args=[self.flight.verification_id]))
        self.client.logout()
        self.assertEqual(self.client.get(reverse("verify", args=[self.flight.verification_id])).status_code, 404)

    def test_certificate_pdf_requires_owner_authentication(self):
        url = reverse("certificate_pdf", args=[self.flight.verification_id])

        anonymous = self.client.get(url)
        self.client.force_login(self.other)
        other = self.client.get(url)
        self.client.force_login(self.owner)
        owner = self.client.get(url)

        self.assertEqual(anonymous.status_code, 302)
        self.assertEqual(other.status_code, 404)
        self.assertEqual(owner.status_code, 200)
        self.assertEqual(owner["Content-Type"], "application/pdf")

    def test_public_consultation_does_not_redirect_private_flight(self):
        response = self.client.post(
            reverse("public_consultation"),
            data={"verification_code": str(self.flight.verification_id)},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Atestado nao encontrado")


class P0SecurityTests(SaaSSecurityTestCase):
    def test_login_page_does_not_expose_demo_credentials(self):
        response = self.client.get(reverse("login"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Demo local")
        self.assertNotContains(response, "demo@atestoaero.com.br")

    def test_admin_link_hidden_for_regular_user_and_shown_for_staff(self):
        self.client.force_login(self.owner)
        regular = self.client.get(reverse("dashboard"))
        self.assertNotContains(regular, 'href="/admin/"')

        self.client.force_login(self.staff)
        staff = self.client.get(reverse("dashboard"))
        self.assertContains(staff, 'href="/admin/"')

    def test_seed_without_demo_user_does_not_create_demo_account(self):
        call_command("seed_mvp", verbosity=0)

        self.assertFalse(get_user_model().objects.filter(username="demo@atestoaero.com.br").exists())

    def test_seed_demo_user_requires_password_env(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(CommandError):
                call_command("seed_mvp", demo_user=True, verbosity=0)

    @override_settings(DEBUG=True)
    def test_seed_demo_user_is_regular_user_without_admin_access(self):
        with patch.dict(os.environ, {"ATESTOAERO_DEMO_PASSWORD": "senha-demo-local-forte"}, clear=False):
            call_command("seed_mvp", demo_user=True, verbosity=0)

        demo = get_user_model().objects.get(username="demo@atestoaero.com.br")
        self.assertFalse(demo.is_staff)
        self.assertFalse(demo.is_superuser)
        self.client.force_login(demo)
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_document_without_file_shows_sem_anexo(self):
        OperatorDocument.objects.create(owner=self.owner, document_type="insurance", title="Seguro sem anexo")
        self.client.force_login(self.owner)

        response = self.client.get(reverse("documents"))

        self.assertContains(response, "sem anexo")

    def test_stub_signature_is_labeled_as_demo_without_icp_validity(self):
        flight = self.create_flight()
        certificate = Certificate.objects.create(
            flight_log=flight,
            data_sha256="b" * 64,
            pdf_sha256="c" * 64,
            signature_provider="stub-icp-brasil",
            signature_status="signed",
        )

        self.assertTrue(certificate.is_signature_demo)
        self.assertIn("sem assinatura ICP-Brasil real", certificate.signature_evidence_label)
        self.assertIn("sem validade ICP-Brasil", certificate.signature_status_label)
