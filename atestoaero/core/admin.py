from django.contrib import admin

from .models import (
    AuditEvent,
    Certificate,
    ComplianceCheck,
    Drone,
    FlightDocumentEvidence,
    FlightLog,
    OperatorDocument,
    PesticideLabel,
    TelemetryPoint,
)


@admin.register(Drone)
class DroneAdmin(admin.ModelAdmin):
    list_display = ("nickname", "model", "serial_number", "anac_registration", "active")
    search_fields = ("nickname", "serial_number")


@admin.register(PesticideLabel)
class PesticideLabelAdmin(admin.ModelAdmin):
    list_display = ("name", "crop", "min_wind_speed_kmh", "max_wind_speed_kmh", "max_temperature_c", "active")
    search_fields = ("name", "active_ingredient")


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
        "original_sha256",
    )
    readonly_fields = ("verification_id", "processing_task_id", "original_sha256", "extracted_summary", "processing_error")
    list_filter = ("status", "conformity_status", "activity_type", "application_type", "product_class")
    inlines = [TelemetryPointInline]


@admin.register(ComplianceCheck)
class ComplianceCheckAdmin(admin.ModelAdmin):
    list_display = ("flight_log", "status", "created_at")


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ("flight_log", "pdf_sha256", "signature_provider", "signature_status", "signature_protocol", "signed_at")
    readonly_fields = (
        "data_sha256",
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
