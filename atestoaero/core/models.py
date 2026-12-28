import hashlib
import json
import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def upload_to_flight_log(instance, filename):
    return f"flight-logs/{timezone.now():%Y/%m}/{instance.verification_id}/{filename}"


def upload_to_certificate(instance, filename):
    return f"certificates/{timezone.now():%Y/%m}/{instance.flight_log.verification_id}/{filename}"


def upload_to_operator_document(instance, filename):
    return f"operator-documents/{timezone.now():%Y/%m}/{instance.owner_id}/{filename}"


class Drone(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="responsável",
        on_delete=models.PROTECT,
        related_name="drones",
        null=True,
    )
    nickname = models.CharField("apelido", max_length=120)
    model = models.CharField("modelo", max_length=80, default="DJI Agras T40")
    serial_number = models.CharField("número de série", max_length=120, unique=True)
    anac_registration = models.CharField("registro ANAC", max_length=80, blank=True)
    active = models.BooleanField("ativo", default=True)

    class Meta:
        ordering = ["nickname"]
        verbose_name = "drone"
        verbose_name_plural = "drones"

    def __str__(self):
        return f"{self.nickname} - {self.model}"


class PesticideLabel(models.Model):
    SOURCE_SYSTEM_CHOICES = [
        ("mapa_agrofit", "MAPA / AGROFIT"),
        ("anvisa", "Anvisa"),
        ("ibama", "Ibama"),
        ("fabricante", "Fabricante"),
        ("agrodefesa_go", "Agrodefesa-GO"),
        ("manual", "Cadastro manual"),
    ]
    MANUAL_REVIEW_STATUS_CHOICES = [
        ("pending", "Pendente de revisão"),
        ("reviewed", "Revisado manualmente"),
        ("approved", "Aprovado para piloto"),
        ("rejected", "Rejeitado"),
    ]

    name = models.CharField("nome comercial", max_length=180)
    registration_number = models.CharField("número de registro", max_length=80, blank=True)
    active_ingredient = models.CharField("ingrediente ativo", max_length=180, blank=True)
    crop = models.CharField("cultura", max_length=80, default="soja")
    application_method = models.CharField("modalidade de aplicação", max_length=120, blank=True)
    dose_min = models.DecimalField("dose mínima", max_digits=10, decimal_places=3, null=True, blank=True)
    dose_max = models.DecimalField("dose máxima", max_digits=10, decimal_places=3, null=True, blank=True)
    dose_unit = models.CharField("unidade da dose", max_length=40, default="L/ha", blank=True)
    min_wind_speed_kmh = models.DecimalField("vento mínimo (km/h)", max_digits=5, decimal_places=2, default=3)
    max_wind_speed_kmh = models.DecimalField("vento máximo (km/h)", max_digits=5, decimal_places=2, default=10)
    max_temperature_c = models.DecimalField("temperatura máxima (°C)", max_digits=5, decimal_places=2, default=30)
    min_relative_humidity_pct = models.DecimalField("umidade relativa mínima (%)", max_digits=5, decimal_places=2, default=55)
    water_body_buffer_m = models.PositiveIntegerField("distância mínima de corpos d'água (m)", default=250)
    source = models.CharField("fonte da regra", max_length=240, default="Agrofit/bula oficial - validar antes de produção")
    source_system = models.CharField("sistema de origem", max_length=32, choices=SOURCE_SYSTEM_CHOICES, default="mapa_agrofit")
    source_url = models.URLField("URL da fonte", max_length=500, blank=True)
    source_captured_at = models.DateTimeField("fonte capturada em", null=True, blank=True)
    source_hash_sha256 = models.CharField("SHA-256 da fonte", max_length=64, blank=True)
    version_date = models.DateField("data da versão", null=True, blank=True)
    manual_review_status = models.CharField(
        "status da revisão manual",
        max_length=16,
        choices=MANUAL_REVIEW_STATUS_CHOICES,
        default="pending",
    )
    manual_review_notes = models.TextField("observações da revisão", blank=True)
    active = models.BooleanField("ativo", default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "bula de defensivo"
        verbose_name_plural = "bulas de defensivos"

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
        ("pesticide", "Aplicação de agrotóxico"),
        ("fertilizer", "Aplicação de fertilizante"),
        ("inoculant", "Aplicação de inoculante"),
        ("soil_corrective", "Aplicação de corretivo"),
        ("seeding", "Semeadura"),
        ("other", "Outro"),
    ]
    APPLICATION_TYPE_CHOICES = [
        ("foliar", "Aplicação foliar"),
        ("soil", "Aplicação em solo"),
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
    PUBLIC_STATUS_CHOICES = [
        ("private", "Privado"),
        ("published", "Publicado"),
        ("revoked", "Revogado"),
    ]

    verification_id = models.UUIDField("código de verificação", default=uuid.uuid4, unique=True, editable=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="criado por",
        on_delete=models.PROTECT,
        related_name="flight_logs",
        null=True,
        blank=True,
    )
    drone = models.ForeignKey(Drone, verbose_name="drone", on_delete=models.PROTECT, related_name="flight_logs")
    pesticide_label = models.ForeignKey(PesticideLabel, verbose_name="bula de defensivo", on_delete=models.PROTECT, related_name="flight_logs")
    operator_name = models.CharField("nome do operador", max_length=160)
    farm_name = models.CharField("fazenda", max_length=160)
    field_name = models.CharField("talhão", max_length=160, blank=True)
    crop = models.CharField("cultura tratada", max_length=80, blank=True)
    treated_area_ha = models.DecimalField("área tratada (ha)", max_digits=10, decimal_places=2, null=True, blank=True)
    activity_type = models.CharField("tipo de atividade", max_length=32, choices=ACTIVITY_TYPE_CHOICES, blank=True)
    application_type = models.CharField("tipo de aplicação", max_length=32, choices=APPLICATION_TYPE_CHOICES, blank=True)
    product_class = models.CharField("classe do produto", max_length=32, choices=PRODUCT_CLASS_CHOICES, blank=True)
    applied_volume_l = models.DecimalField("volume aplicado (L)", max_digits=10, decimal_places=2, null=True, blank=True)
    applied_dose = models.DecimalField("dose aplicada", max_digits=10, decimal_places=3, null=True, blank=True)
    dose_unit = models.CharField("unidade da dose", max_length=40, default="L/ha", blank=True)
    flight_height_m = models.DecimalField("altura de voo (m)", max_digits=7, decimal_places=2, null=True, blank=True)
    wind_direction_deg = models.PositiveSmallIntegerField("direção do vento (graus)", null=True, blank=True)
    nozzle_model = models.CharField("tipo de ponta/bico", max_length=120, blank=True)
    original_file = models.FileField("arquivo original de telemetria", upload_to=upload_to_flight_log)
    original_sha256 = models.CharField("SHA-256 do arquivo original", max_length=64, blank=True)
    wind_speed_kmh = models.DecimalField("velocidade do vento (km/h)", max_digits=5, decimal_places=2)
    temperature_c = models.DecimalField("temperatura (°C)", max_digits=5, decimal_places=2)
    relative_humidity_pct = models.DecimalField("umidade relativa (%)", max_digits=5, decimal_places=2)
    water_body_distance_m = models.PositiveIntegerField("distância de corpos d'água (m)")
    extracted_summary = models.JSONField("resumo extraído", default=dict, blank=True)
    status = models.CharField("status do processamento", max_length=16, choices=STATUS_CHOICES, default="uploaded")
    processing_task_id = models.CharField("ID da tarefa de processamento", max_length=120, blank=True)
    conformity_status = models.CharField("status de conformidade", max_length=16, choices=CONFORMITY_CHOICES, default="pending")
    public_status = models.CharField(
        "status da consulta pública",
        max_length=16,
        choices=PUBLIC_STATUS_CHOICES,
        default="private",
    )
    published_at = models.DateTimeField("publicado em", null=True, blank=True)
    public_expires_at = models.DateTimeField("consulta pública expira em", null=True, blank=True)
    processing_error = models.TextField("erro de processamento", blank=True)
    created_at = models.DateTimeField("criado em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    ~models.Q(public_status="published")
                    | (models.Q(published_at__isnull=False) & models.Q(public_expires_at__isnull=False))
                ),
                name="published_flight_requires_window",
            )
        ]
        verbose_name = "registro de voo"
        verbose_name_plural = "registros de voo"

    def __str__(self):
        return f"{self.farm_name} - {self.verification_id}"

    def clean(self):
        super().clean()
        if self.public_status == "published" and (not self.published_at or not self.public_expires_at):
            raise ValidationError({"public_status": "Uma consulta publicada precisa de início e expiração."})
        if not self.created_by_id or not self.drone_id or self.created_by.is_superuser:
            return
        if self.drone.owner_id != self.created_by_id:
            raise ValidationError({"drone": "Selecione um drone vinculado ao operador autenticado."})

    @property
    def is_publicly_available(self):
        if self.public_status != "published" or self.public_expires_at is None:
            return False
        return self.public_expires_at > timezone.now()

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
    flight_log = models.ForeignKey(FlightLog, verbose_name="registro de voo", on_delete=models.CASCADE, related_name="telemetry_points")
    timestamp = models.DateTimeField("data/hora")
    latitude = models.DecimalField("latitude", max_digits=10, decimal_places=7)
    longitude = models.DecimalField("longitude", max_digits=10, decimal_places=7)
    altitude_m = models.DecimalField("altitude (m)", max_digits=7, decimal_places=2, null=True, blank=True)
    speed_kmh = models.DecimalField("velocidade (km/h)", max_digits=7, decimal_places=2, null=True, blank=True)
    swath_width_m = models.DecimalField("largura de faixa (m)", max_digits=7, decimal_places=2, null=True, blank=True)
    flow_l_min = models.DecimalField("vazão (L/min)", max_digits=7, decimal_places=2, null=True, blank=True)
    pressure_bar = models.DecimalField("pressão (bar)", max_digits=7, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["timestamp", "id"]
        verbose_name = "ponto de telemetria"
        verbose_name_plural = "pontos de telemetria"


class ComplianceCheck(models.Model):
    flight_log = models.OneToOneField(FlightLog, verbose_name="registro de voo", on_delete=models.CASCADE, related_name="compliance_check")
    status = models.CharField("status de conformidade", max_length=16, choices=FlightLog.CONFORMITY_CHOICES)
    summary = models.TextField("resumo")
    evaluated_rules = models.JSONField("regras avaliadas", default=list)
    suggestions = models.JSONField("sugestões", default=list)
    created_at = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "verificação de conformidade"
        verbose_name_plural = "verificações de conformidade"


class DriftRiskPrediction(models.Model):
    RISK_LEVEL_CHOICES = [
        ("low", "Baixo"),
        ("moderate", "Moderado"),
        ("high", "Alto"),
        ("critical", "Crítico"),
    ]

    flight_log = models.OneToOneField(
        FlightLog,
        verbose_name="registro de voo",
        on_delete=models.CASCADE,
        related_name="drift_risk",
    )
    score = models.PositiveSmallIntegerField("score de risco")
    probability_pct = models.DecimalField("probabilidade estimada (%)", max_digits=5, decimal_places=2)
    level = models.CharField("nível de risco", max_length=16, choices=RISK_LEVEL_CHOICES)
    label = models.CharField("rótulo executivo", max_length=80)
    model_version = models.CharField("versão do modelo", max_length=40, default="atestoaero-risk-v1")
    summary = models.TextField("resumo preditivo")
    factors = models.JSONField("fatores explicativos", default=list)
    recommendations = models.JSONField("recomendações operacionais", default=list)
    feature_payload = models.JSONField("variáveis do modelo", default=dict, blank=True)
    created_at = models.DateTimeField("criado em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        verbose_name = "predição de risco de deriva"
        verbose_name_plural = "predições de risco de deriva"

    def __str__(self):
        return f"{self.flight_log.verification_id} - {self.label} ({self.score})"


class Certificate(models.Model):
    SIGNATURE_STATUS_CHOICES = [
        ("pending", "Pendente"),
        ("signed", "Assinado"),
        ("failed", "Falhou"),
    ]

    flight_log = models.OneToOneField(FlightLog, verbose_name="registro de voo", on_delete=models.CASCADE, related_name="certificate")
    pdf = models.FileField("PDF assinado", upload_to=upload_to_certificate)
    data_sha256 = models.CharField("SHA-256 dos dados", max_length=64)
    data_schema_version = models.CharField("versão do schema dos dados", max_length=16, default="v2")
    data_payload = models.JSONField("payload canônico dos dados", default=dict, blank=True, editable=False)
    pdf_sha256 = models.CharField("SHA-256 do PDF", max_length=64)
    signature_provider = models.CharField("provedor da assinatura", max_length=80, default="stub-icp-brasil")
    signature_protocol = models.CharField("protocolo da assinatura", max_length=120, blank=True)
    signature_status = models.CharField("status da assinatura", max_length=16, choices=SIGNATURE_STATUS_CHOICES, default="signed")
    signature_metadata = models.JSONField("metadados da assinatura", default=dict, blank=True)
    signature_error = models.TextField("erro da assinatura", blank=True)
    signed_at = models.DateTimeField("assinado em", default=timezone.now)
    created_at = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "atestado digital"
        verbose_name_plural = "atestados digitais"

    @property
    def signature_provider_label(self):
        provider = (self.signature_provider or "").lower()
        if provider == "bry":
            return "Bry/PAdES"
        if provider == "stub-icp-brasil":
            return "Demonstração local (sem assinatura ICP-Brasil)"
        return self.signature_provider or "Pendente"

    @property
    def signature_environment(self):
        metadata = self.signature_metadata or {}
        endpoint = str(metadata.get("endpoint", "")).lower()
        if "hom.bry.com.br" in endpoint or "cloud-hom.bry.com.br" in endpoint:
            return "homologation"
        if (self.signature_provider or "").lower() == "stub-icp-brasil":
            return "demo"
        if endpoint:
            return "production"
        return "unknown"

    @property
    def signature_environment_label(self):
        labels = {
            "homologation": "Homologação",
            "production": "Produção",
            "demo": "Demonstração local",
            "unknown": "Não informado",
        }
        return labels.get(self.signature_environment, "Não informado")

    @property
    def is_signature_homologation(self):
        return self.signature_environment == "homologation"

    @property
    def is_signature_demo(self):
        return self.signature_environment == "demo"

    @property
    def signature_status_label(self):
        if self.is_signature_demo:
            return "Demonstração — sem validade ICP-Brasil"
        return self.get_signature_status_display()

    @property
    def signature_operation_id(self):
        metadata = self.signature_metadata or {}
        return metadata.get("operation_id") or self.signature_protocol

    @property
    def signature_operation_document_hash(self):
        metadata = self.signature_metadata or {}
        return metadata.get("operation_document_hash", "")

    @property
    def signature_operation_document_name(self):
        metadata = self.signature_metadata or {}
        return metadata.get("operation_document_name", "")

    @property
    def signature_response_mode(self):
        metadata = self.signature_metadata or {}
        return metadata.get("response_mode", "")

    @property
    def signature_evidence_label(self):
        if self.is_signature_demo:
            return "Demonstração local — PDF sem assinatura ICP-Brasil real"
        status = self.get_signature_status_display()
        return f"{self.signature_provider_label} - {status} ({self.signature_environment_label})"


class OperatorDocument(models.Model):
    TYPE_CHOICES = [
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

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="responsável", on_delete=models.PROTECT, related_name="operator_documents")
    document_type = models.CharField("tipo de documento", max_length=32, choices=TYPE_CHOICES)
    title = models.CharField("título", max_length=160)
    identifier = models.CharField("identificador", max_length=120, blank=True)
    issuer = models.CharField("órgão emissor", max_length=160, blank=True)
    issued_at = models.DateField("emitido em", null=True, blank=True)
    expires_at = models.DateField("vence em", null=True, blank=True)
    file = models.FileField("arquivo", upload_to=upload_to_operator_document, blank=True)
    file_sha256 = models.CharField("SHA-256 do arquivo", max_length=64, blank=True)
    notes = models.TextField("observações", blank=True)
    created_at = models.DateTimeField("criado em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        ordering = ["expires_at", "title"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "document_type", "identifier"],
                condition=~models.Q(identifier=""),
                name="uniq_operator_doc_owner_type_id",
            )
        ]
        verbose_name = "documento do operador"
        verbose_name_plural = "documentos do operador"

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
            "valid": "Válido",
            "expiring": "Vence em breve",
            "expired": "Vencido",
            "unknown": "Sem vencimento",
        }[self.status]


class FlightDocumentEvidence(models.Model):
    STATUS_CHOICES = [
        ("valid", "Válido"),
        ("expiring", "Vence em breve"),
        ("expired", "Vencido"),
        ("unknown", "Sem vencimento"),
        ("missing", "Ausente"),
    ]

    flight_log = models.ForeignKey(FlightLog, verbose_name="registro de voo", on_delete=models.CASCADE, related_name="document_evidence")
    operator_document = models.ForeignKey(
        OperatorDocument,
        verbose_name="documento do operador",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="flight_evidence",
    )
    document_type = models.CharField("tipo de documento", max_length=32, choices=OperatorDocument.TYPE_CHOICES)
    title = models.CharField("título", max_length=160)
    identifier = models.CharField("identificador", max_length=120, blank=True)
    issuer = models.CharField("órgão emissor", max_length=160, blank=True)
    issued_at = models.DateField("emitido em", null=True, blank=True)
    expires_at = models.DateField("vence em", null=True, blank=True)
    file_sha256 = models.CharField("SHA-256 do arquivo", max_length=64, blank=True)
    status = models.CharField("situação", max_length=16, choices=STATUS_CHOICES)
    required = models.BooleanField("obrigatório", default=True)
    operation_date = models.DateField("data da operação")
    captured_at = models.DateTimeField("capturado em", default=timezone.now)

    class Meta:
        ordering = ["document_type"]
        constraints = [
            models.UniqueConstraint(fields=["flight_log", "document_type"], name="unique_document_evidence_per_flight")
        ]
        verbose_name = "evidência documental do voo"
        verbose_name_plural = "evidências documentais dos voos"

    def __str__(self):
        return f"{self.flight_log.verification_id} - {self.get_document_type_display()}: {self.get_status_display()}"


class AuditEvent(models.Model):
    created_at = models.DateTimeField("criado em", default=timezone.now, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="ator",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
    )
    action = models.CharField("ação", max_length=80, editable=False)
    object_type = models.CharField("tipo do objeto", max_length=120, editable=False)
    object_id = models.CharField("ID do objeto", max_length=80, editable=False)
    payload = models.JSONField("dados do evento", default=dict, editable=False)
    previous_hash = models.CharField("hash anterior", max_length=64, blank=True, editable=False)
    event_hash = models.CharField("hash do evento", max_length=64, unique=True, editable=False)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = "evento de auditoria"
        verbose_name_plural = "eventos de auditoria"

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
