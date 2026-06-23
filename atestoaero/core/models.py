import hashlib
import json
import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils import timezone


def upload_to_flight_log(instance, filename):
    return f"flight-logs/{timezone.now():%Y/%m}/{instance.verification_id}/{filename}"


def upload_to_certificate(instance, filename):
    return f"certificates/{timezone.now():%Y/%m}/{instance.flight_log.verification_id}/{filename}"


def upload_to_operator_document(instance, filename):
    return f"operator-documents/{timezone.now():%Y/%m}/{instance.owner_id}/{filename}"


class Drone(models.Model):
    nickname = models.CharField(max_length=120)
    model = models.CharField(max_length=80, default="DJI Agras T40")
    serial_number = models.CharField(max_length=120, unique=True)
    anac_registration = models.CharField(max_length=80, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["nickname"]

    def __str__(self):
        return f"{self.nickname} - {self.model}"


class PesticideLabel(models.Model):
    name = models.CharField(max_length=180)
    active_ingredient = models.CharField(max_length=180, blank=True)
    crop = models.CharField(max_length=80, default="soja")
    min_wind_speed_kmh = models.DecimalField(max_digits=5, decimal_places=2, default=3)
    max_wind_speed_kmh = models.DecimalField(max_digits=5, decimal_places=2, default=10)
    max_temperature_c = models.DecimalField(max_digits=5, decimal_places=2, default=30)
    min_relative_humidity_pct = models.DecimalField(max_digits=5, decimal_places=2, default=55)
    water_body_buffer_m = models.PositiveIntegerField(default=250)
    source = models.CharField(max_length=240, default="Agrofit/bula oficial - validar antes de producao")
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.crop})"


class FlightLog(models.Model):
    STATUS_CHOICES = [
        ("uploaded", "Enviado"),
        ("processing", "Processando"),
        ("processed", "Processado"),
        ("failed", "Falhou"),
    ]
    ACTIVITY_TYPE_CHOICES = [
        ("pesticide", "Aplicacao de agrotóxico"),
        ("fertilizer", "Aplicacao de fertilizante"),
        ("inoculant", "Aplicacao de inoculante"),
        ("soil_corrective", "Aplicacao de corretivo"),
        ("seeding", "Semeadura"),
        ("other", "Outro"),
    ]
    APPLICATION_TYPE_CHOICES = [
        ("foliar", "Aplicacao foliar"),
        ("soil", "Aplicacao em solo"),
        ("seeding", "Semeadura"),
        ("other", "Outro"),
    ]
    PRODUCT_CLASS_CHOICES = [
        ("fungicide", "Fungicida"),
        ("herbicide", "Herbicida"),
        ("insecticide", "Inseticida"),
        ("fertilizer", "Fertilizante"),
        ("adjuvant", "Adjuvante"),
        ("inoculant", "Inoculante"),
        ("soil_corrective", "Corretivo"),
        ("seed", "Semente"),
        ("other", "Outro"),
    ]
    CONFORMITY_CHOICES = [
        ("pending", "Pendente"),
        ("green", "Verde"),
        ("yellow", "Amarelo"),
        ("red", "Vermelho"),
    ]

    verification_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="flight_logs",
        null=True,
        blank=True,
    )
    drone = models.ForeignKey(Drone, on_delete=models.PROTECT, related_name="flight_logs")
    pesticide_label = models.ForeignKey(PesticideLabel, on_delete=models.PROTECT, related_name="flight_logs")
    operator_name = models.CharField(max_length=160)
    farm_name = models.CharField(max_length=160)
    field_name = models.CharField(max_length=160, blank=True)
    crop = models.CharField(max_length=80, blank=True)
    treated_area_ha = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    activity_type = models.CharField(max_length=32, choices=ACTIVITY_TYPE_CHOICES, blank=True)
    application_type = models.CharField(max_length=32, choices=APPLICATION_TYPE_CHOICES, blank=True)
    product_class = models.CharField(max_length=32, choices=PRODUCT_CLASS_CHOICES, blank=True)
    applied_volume_l = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    applied_dose = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    dose_unit = models.CharField(max_length=40, default="L/ha", blank=True)
    flight_height_m = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    wind_direction_deg = models.PositiveSmallIntegerField(null=True, blank=True)
    nozzle_model = models.CharField(max_length=120, blank=True)
    original_file = models.FileField(upload_to=upload_to_flight_log)
    original_sha256 = models.CharField(max_length=64, blank=True)
    wind_speed_kmh = models.DecimalField(max_digits=5, decimal_places=2)
    temperature_c = models.DecimalField(max_digits=5, decimal_places=2)
    relative_humidity_pct = models.DecimalField(max_digits=5, decimal_places=2)
    water_body_distance_m = models.PositiveIntegerField()
    extracted_summary = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="uploaded")
    processing_task_id = models.CharField(max_length=120, blank=True)
    conformity_status = models.CharField(max_length=16, choices=CONFORMITY_CHOICES, default="pending")
    processing_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.farm_name} - {self.verification_id}"

    def calculate_file_hash(self):
        hasher = hashlib.sha256()
        self.original_file.open("rb")
        try:
            for chunk in self.original_file.chunks():
                hasher.update(chunk)
        finally:
            self.original_file.close()
        return hasher.hexdigest()


class TelemetryPoint(models.Model):
    flight_log = models.ForeignKey(FlightLog, on_delete=models.CASCADE, related_name="telemetry_points")
    timestamp = models.DateTimeField()
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    altitude_m = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    speed_kmh = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    swath_width_m = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    flow_l_min = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    pressure_bar = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["timestamp", "id"]


class ComplianceCheck(models.Model):
    flight_log = models.OneToOneField(FlightLog, on_delete=models.CASCADE, related_name="compliance_check")
    status = models.CharField(max_length=16, choices=FlightLog.CONFORMITY_CHOICES)
    summary = models.TextField()
    evaluated_rules = models.JSONField(default=list)
    suggestions = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)


class Certificate(models.Model):
    SIGNATURE_STATUS_CHOICES = [
        ("pending", "Pendente"),
        ("signed", "Assinado"),
        ("failed", "Falhou"),
    ]

    flight_log = models.OneToOneField(FlightLog, on_delete=models.CASCADE, related_name="certificate")
    pdf = models.FileField(upload_to=upload_to_certificate)
    data_sha256 = models.CharField(max_length=64)
    pdf_sha256 = models.CharField(max_length=64)
    signature_provider = models.CharField(max_length=80, default="stub-icp-brasil")
    signature_protocol = models.CharField(max_length=120, blank=True)
    signature_status = models.CharField(max_length=16, choices=SIGNATURE_STATUS_CHOICES, default="signed")
    signature_metadata = models.JSONField(default=dict, blank=True)
    signature_error = models.TextField(blank=True)
    signed_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)


class OperatorDocument(models.Model):
    TYPE_CHOICES = [
        ("cafir", "CAFir / Imovel rural"),
        ("insurance", "Seguro"),
        ("anac_license", "Habilitacao ANAC"),
        ("operator_certificate", "Certificado do operador"),
        ("drone_registration", "Registro do drone"),
        ("other", "Outro"),
    ]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="operator_documents")
    document_type = models.CharField(max_length=32, choices=TYPE_CHOICES)
    title = models.CharField(max_length=160)
    identifier = models.CharField(max_length=120, blank=True)
    issuer = models.CharField(max_length=160, blank=True)
    issued_at = models.DateField(null=True, blank=True)
    expires_at = models.DateField(null=True, blank=True)
    file = models.FileField(upload_to=upload_to_operator_document, blank=True)
    file_sha256 = models.CharField(max_length=64, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["expires_at", "title"]

    def __str__(self):
        return f"{self.title} - {self.get_document_type_display()}"

    def calculate_file_hash(self):
        if not self.file:
            return ""
        hasher = hashlib.sha256()
        self.file.open("rb")
        try:
            for chunk in self.file.chunks():
                hasher.update(chunk)
        finally:
            self.file.close()
        return hasher.hexdigest()

    @property
    def days_until_expiration(self):
        if not self.expires_at:
            return None
        return (self.expires_at - timezone.localdate()).days

    @property
    def status(self):
        days = self.days_until_expiration
        if days is None:
            return "unknown"
        if days < 0:
            return "expired"
        if days <= 30:
            return "expiring"
        return "valid"

    @property
    def status_label(self):
        return {
            "valid": "Valido",
            "expiring": "Vence em breve",
            "expired": "Vencido",
            "unknown": "Sem vencimento",
        }[self.status]


class FlightDocumentEvidence(models.Model):
    STATUS_CHOICES = [
        ("valid", "Valido"),
        ("expiring", "Vence em breve"),
        ("expired", "Vencido"),
        ("unknown", "Sem vencimento"),
        ("missing", "Ausente"),
    ]

    flight_log = models.ForeignKey(FlightLog, on_delete=models.CASCADE, related_name="document_evidence")
    operator_document = models.ForeignKey(
        OperatorDocument,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="flight_evidence",
    )
    document_type = models.CharField(max_length=32, choices=OperatorDocument.TYPE_CHOICES)
    title = models.CharField(max_length=160)
    identifier = models.CharField(max_length=120, blank=True)
    issuer = models.CharField(max_length=160, blank=True)
    issued_at = models.DateField(null=True, blank=True)
    expires_at = models.DateField(null=True, blank=True)
    file_sha256 = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES)
    required = models.BooleanField(default=True)
    operation_date = models.DateField()
    captured_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["document_type"]
        constraints = [
            models.UniqueConstraint(fields=["flight_log", "document_type"], name="unique_document_evidence_per_flight")
        ]

    def __str__(self):
        return f"{self.flight_log.verification_id} - {self.get_document_type_display()}: {self.get_status_display()}"


class AuditEvent(models.Model):
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
    )
    action = models.CharField(max_length=80, editable=False)
    object_type = models.CharField(max_length=120, editable=False)
    object_id = models.CharField(max_length=80, editable=False)
    payload = models.JSONField(default=dict, editable=False)
    previous_hash = models.CharField(max_length=64, blank=True, editable=False)
    event_hash = models.CharField(max_length=64, unique=True, editable=False)

    class Meta:
        ordering = ["created_at", "id"]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Audit events are immutable.")
        previous = AuditEvent.objects.order_by("-id").first()
        self.previous_hash = previous.event_hash if previous else ""
        canonical = json.dumps(
            {
                "created_at": self.created_at.isoformat(),
                "actor_id": self.actor_id,
                "action": self.action,
                "object_type": self.object_type,
                "object_id": self.object_id,
                "payload": self.payload,
                "previous_hash": self.previous_hash,
            },
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )
        self.event_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Audit events cannot be deleted.")


def audit(action, obj, payload=None, actor=None):
    serialized_payload = json.loads(json.dumps(payload or {}, default=str))
    return AuditEvent.objects.create(
        actor=actor,
        action=action,
        object_type=obj.__class__.__name__,
        object_id=str(obj.pk),
        payload=serialized_payload,
    )
