"""Django validation shared by incident workspace entry points."""

from django import forms
from django.utils.translation import gettext_lazy as _
from babybuddy.widgets import DateTimeInput
from core.incident_models import Incident, IncidentType
from core.widgets import ChildRadioSelect, PillRadioSelect


class IncidentTypeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["name"] = str(self.instance)

    def clean_name(self):
        name = self.cleaned_data["name"]
        if self.instance.pk and name == str(self.instance):
            return self.instance.name
        return name

    class Meta:
        model = IncidentType
        fields = ["name"]


class IncidentForm(forms.ModelForm):
    intensity = forms.ChoiceField(
        label=_("Intensity"),
        required=False,
        widget=PillRadioSelect,
        choices=[
            ("", _("Not specified")),
            *Incident._meta.get_field("intensity").choices,
        ],
    )

    class Meta:
        model = Incident
        fields = ["child", "situation", "time", "intensity", "notes"]
        labels = {"time": _("Occurred at")}
        widgets = {
            "child": ChildRadioSelect,
            "situation": PillRadioSelect,
            "intensity": PillRadioSelect,
            "time": DateTimeInput,
            "notes": forms.Textarea(attrs={"rows": 4}),
        }
