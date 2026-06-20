from django import forms

from .models import FlightLog, OperatorDocument


class FlightLogForm(forms.ModelForm):
    class Meta:
        model = FlightLog
        fields = [
            "drone",
            "pesticide_label",
            "operator_name",
            "farm_name",
            "field_name",
            "wind_speed_kmh",
            "temperature_c",
            "relative_humidity_pct",
            "water_body_distance_m",
            "original_file",
        ]
        widgets = {
            "operator_name": forms.TextInput(attrs={"placeholder": "Nome do operador"}),
            "farm_name": forms.TextInput(attrs={"placeholder": "Fazenda"}),
            "field_name": forms.TextInput(attrs={"placeholder": "Talhao"}),
        }


class OperatorDocumentForm(forms.ModelForm):
    class Meta:
        model = OperatorDocument
        fields = [
            "document_type",
            "title",
            "identifier",
            "issuer",
            "issued_at",
            "expires_at",
            "file",
            "notes",
        ]
        widgets = {
            "issued_at": forms.DateInput(attrs={"type": "date"}),
            "expires_at": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 4}),
        }
