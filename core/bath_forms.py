"""Bath input shared by workspace clients."""

from django import forms
from babybuddy.widgets import DateTimeInput
from core.bath_models import Bath
from core.widgets import ChildRadioSelect


class BathForm(forms.ModelForm):
    class Meta:
        model = Bath
        fields = ["child", "time", "notes"]
        widgets = {
            "child": ChildRadioSelect,
            "time": DateTimeInput,
            "notes": forms.Textarea(attrs={"rows": 3}),
        }
