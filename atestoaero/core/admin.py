from django.contrib import admin

from .models import (
    AuditEvent,
    Certificate,
    ComplianceCheck,
    DriftRiskPrediction,
    Drone,
    FlightDocumentEvidence,
    FlightLog,
    OperatorDocument,
    PesticideLabel,
    TelemetryPoint,
)

admin.site.site_header = "Administração AtestoAero"
admin.site.site_title = "AtestoAero"
admin.site.index_title = "Cartório Digital da Deriva"


@admin.register(Drone)
class DroneAdmin(admin.ModelAdmin):
    list_display = ("nickname", "owner", "model", "serial_number", "anac_registration", "active")
    list_filter = ("active",)
    search_fields = ("nickname", "serial_number", "owner__username", "owner__email")


@admin.register(PesticideLabel)
class PesticideLabelAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "registration_number",
        "crop",
        "source_system",
        "manual_review_status",
        "dose_range",
        "wind_range",
        "max_temperature_c",
        "active",
    )
    search_fields = ("name", "registration_number", "active_ingredient", "source")
    list_filter = ("source_system", "manual_review_status", "crop", "active")
    readonly_fields = ("source_captured_at",)
    fieldsets = (
        (
            "Identificação oficial",
            {
                "fields": (
                    "name",
                    "registration_number",
                    "active_ingredient",
                    "crop",
                    "application_method",
                    "active",
                )
            },
        ),
        (
            "Dose e limites operacionais",
            {
                "fields": (
                    "dose_min",
                    "dose_max",
                    "dose_unit",
                    "min_wind_speed_kmh",
                    "max_wind_speed_kmh",
                    "max_temperature_c",
                    "min_relative_humidity_pct",
                    "water_body_buffer_m",
                )
            },
        ),
        (
            "Fonte homologável",
            {
                "fields": (
                    "source_system",
                    "source",
                    "source_url",
                    "source_captured_at",
                    "source_hash_sha256",
                    "version_date",
                )
            },
        ),
        (
            "Revisão manual",
            {
                "fields": (
                    "manual_review_status",
                    "manual_review_notes",
                )
            },
        ),
    )

    @admin.display(description="Dose")
    def dose_range(self, obj):
        if obj.dose_min is None and obj.dose_max is None:
            return "-"
        if obj.dose_min == obj.dose_max or obj.dose_max is None:
            return f"{obj.dose_min} {obj.dose_unit}".strip()
        if obj.dose_min is None:
            return f"até {obj.dose_max} {obj.dose_unit}".strip()
        return f"{obj.dose_min} a {obj.dose_max} {obj.dose_unit}".strip()

    @admin.display(description="Vento")
    def wind_range(self, obj):
        return f"{obj.min_wind_speed_kmh} a {obj.max_wind_speed_kmh} km/h"


class TelemetryPointInline(admin.TabularInline):
    model = TelemetryPoint
    extra = 0
    readonly_fields = ("timestamp", "latitude", "longitude", "altitude_m", "speed_kmh", "swath_width_m", "flow_l_min", "pressure_bar")


@admin.register(FlightLog)
class FlightLogAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "farm_name",
        "created_by",
        "drone",
        "pesticide_label",
        "crop",
        "treated_area_ha",
        "status",
        "processing_task_id",
        "conformity_status",
        "public_status",
        "public_expires_at",
        "original_sha256",
    )
    readonly_fields = (
        "verification_id",
        "processing_task_id",
        "original_sha256",
        "extracted_summary",
        "processing_error",
        "published_at",
    )
    list_filter = ("status", "conformity_status", "public_status", "activity_type", "application_type", "product_class")
    inlines = [TelemetryPointInline]


@admin.register(ComplianceCheck)
class ComplianceCheckAdmin(admin.ModelAdmin):
    list_display = ("flight_log", "status", "created_at")


@admin.register(DriftRiskPrediction)
class DriftRiskPredictionAdmin(admin.ModelAdmin):
    list_display = ("flight_log", "score", "probability_pct", "level", "model_version", "updated_at")
    list_filter = ("level", "model_version")
    search_fields = ("flight_log__verification_id", "flight_log__farm_name", "summary")
    readonly_fields = (
        "flight_log",
        "score",
        "probability_pct",
        "level",
        "label",
        "model_version",
        "summary",
        "factors",
        "recommendations",
        "feature_payload",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ("flight_log", "data_schema_version", "pdf_sha256", "signature_provider", "signature_status", "signature_protocol", "signed_at")
    readonly_fields = (
        "data_sha256",
        "data_schema_version",
        "data_payload",
        "pdf_sha256",
        "signature_provider",
        "signature_protocol",
        "signature_status",
        "signature_metadata",
        "signature_error",
        "signed_at",
    )


@admin.register(OperatorDocument)
class OperatorDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "document_type", "identifier", "expires_at", "status_label", "file_sha256", "updated_at")
    list_filter = ("document_type", "expires_at")
    search_fields = ("title", "identifier", "issuer", "owner__username", "owner__email")
    readonly_fields = ("file_sha256", "created_at", "updated_at")

    @admin.display(description="Situação")
    def status_label(self, obj):
        return obj.status_label


@admin.register(FlightDocumentEvidence)
class FlightDocumentEvidenceAdmin(admin.ModelAdmin):
    list_display = ("flight_log", "document_type", "title", "status", "operation_date", "expires_at", "file_sha256")
    list_filter = ("document_type", "status", "operation_date")
    search_fields = ("flight_log__verification_id", "title", "identifier", "issuer", "file_sha256")
    readonly_fields = (
        "flight_log",
        "operator_document",
        "document_type",
        "title",
        "identifier",
        "issuer",
        "issued_at",
        "expires_at",
        "file_sha256",
        "status",
        "required",
        "operation_date",
        "captured_at",
    )

    def has_add_permission(self, request):
        return False


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "object_type", "object_id", "event_hash")
    readonly_fields = ("created_at", "actor", "action", "object_type", "object_id", "payload", "previous_hash", "event_hash")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
