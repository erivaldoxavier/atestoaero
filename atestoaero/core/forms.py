from django import forms

from .models import Drone, FlightLog, OperatorDocument


class FlightLogForm(forms.ModelForm):
    class Meta:
        model = FlightLog
        fields = [
            "drone",
            "pesticide_label",
            "operator_name",
            "farm_name",
            "field_name",
            "crop",
            "treated_area_ha",
            "activity_type",
            "application_type",
            "product_class",
            "applied_volume_l",
            "applied_dose",
            "dose_unit",
            "flight_height_m",
            "wind_speed_kmh",
            "wind_direction_deg",
            "temperature_c",
            "relative_humidity_pct",
            "water_body_distance_m",
            "nozzle_model",
            "original_file",
        ]
        widgets = {
            "operator_name": forms.TextInput(attrs={"placeholder": "Nome do operador"}),
            "farm_name": forms.TextInput(attrs={"placeholder": "Fazenda"}),
            "field_name": forms.TextInput(attrs={"placeholder": "Talhao"}),
            "crop": forms.TextInput(attrs={"placeholder": "Ex.: soja"}),
            "nozzle_model": forms.TextInput(attrs={"placeholder": "Ex.: XR 110015 / leque plano"}),
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        drones = Drone.objects.filter(active=True).select_related("owner")
        if owner and not owner.is_superuser:
            drones = drones.filter(owner=owner)
        self.fields["drone"].queryset = drones
        required_fields = [
            "crop",
            "treated_area_ha",
            "activity_type",
            "application_type",
            "product_class",
            "applied_volume_l",
            "applied_dose",
            "dose_unit",
            "flight_height_m",
            "wind_direction_deg",
            "nozzle_model",
        ]
        for field_name in required_fields:
            self.fields[field_name].required = True

        self.fields["crop"].initial = self.fields["crop"].initial or "soja"
        self.fields["activity_type"].initial = self.fields["activity_type"].initial or "pesticide"
        self.fields["application_type"].initial = self.fields["application_type"].initial or "foliar"
        self.fields["product_class"].initial = self.fields["product_class"].initial or "fungicide"
        self.fields["dose_unit"].initial = self.fields["dose_unit"].initial or "L/ha"

    def clean_wind_direction_deg(self):
        value = self.cleaned_data.get("wind_direction_deg")
        if value is not None and value > 359:
            raise forms.ValidationError("Informe direcao do vento entre 0 e 359 graus.")
        return value


class OperatorDocumentForm(forms.ModelForm):
    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean(self):
        cleaned_data = super().clean()
        document_type = cleaned_data.get("document_type")
        identifier = cleaned_data.get("identifier", "").strip()
        cleaned_data["identifier"] = identifier
        if not self.owner or not document_type or not identifier:
            return cleaned_data

        duplicates = OperatorDocument.objects.filter(
            owner=self.owner,
            document_type=document_type,
            identifier=identifier,
        ).exclude(pk=self.instance.pk)
        if duplicates.exists():
            self.add_error(
                "identifier",
                "Já existe um documento deste tipo com o mesmo identificador.",
            )
        return cleaned_data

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
