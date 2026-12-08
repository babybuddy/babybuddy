"""Django adapters for per-child diaper brand preferences."""

from django import forms
from django.utils import translation
from django.utils.translation import gettext_lazy as _
from .diaper_inventory import SIZE_IDS, regional_catalog
from .diaper_size_forecast import size_reference
from .widgets import PillRadioSelect


class DiaperBrandFields(forms.Form):
    diaper_limit_mode = forms.ChoiceField(
        label=_("Diaper weight limits"),
        required=False,
        choices=[
            ("default", _("Use default ranges")),
            ("custom", _("Use my brand's ranges")),
        ],
        widget=PillRadioSelect(),
        help_text=_(
            "Choose default ranges to restore the original reference when saving."
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        limits = self.instance.diaper_size_limits
        self.initial["diaper_limit_mode"] = "custom" if limits else "default"
        region, labels = regional_catalog(translation.get_language())
        for size in SIZE_IDS:
            reference = limits.get(size) or size_reference(size)
            for bound, title in (
                ("min", _("Minimum weight — %(size)s (kg)")),
                ("max", _("Maximum weight — %(size)s (kg)")),
            ):
                name = f"diaper_{size}_{bound}_kg"
                self.fields[name] = forms.DecimalField(
                    label=title % {"size": labels[size]},
                    required=False,
                    min_value=0,
                    max_digits=7,
                    decimal_places=2,
                    localize=True,
                    widget=forms.TextInput(
                        attrs={"inputmode": "decimal", "step": "0.01", "min": "0"}
                    ),
                )
                self.initial[name] = reference[bound + "_kg"]
                if self.is_bound and self.data.get("diaper_limit_mode") != "custom":
                    self.fields[name].disabled = True

    def clean(self):
        data = super().clean()
        if "diaper_limit_mode" not in self.data:
            data["diaper_brand"] = self.instance.diaper_brand
            return data
        mode = data.get("diaper_limit_mode")
        if mode == "default":
            self.instance.diaper_size_limits = {}
            data["diaper_brand"] = ""
        elif mode == "custom":
            limits = {}
            for size in SIZE_IDS:
                low_name, high_name = f"diaper_{size}_min_kg", f"diaper_{size}_max_kg"
                low, high = data.get(low_name), data.get(high_name)
                if high == 0 or (low is not None and high is not None and low >= high):
                    self.add_error(
                        high_name,
                        _("The maximum must be positive and greater than the minimum."),
                    )
                limits[size] = {
                    "min_kg": float(low) if low is not None else None,
                    "max_kg": float(high) if high is not None else None,
                }
            if not self.errors:
                self.instance.diaper_size_limits = limits
        elif "diaper_limit_mode" not in self.errors:
            self.add_error("diaper_limit_mode", _("Select a valid choice."))
        return data

    @property
    def diaper_brand_fields(self):
        names = ["diaper_limit_mode", "diaper_brand"] + [
            f"diaper_{size}_{bound}_kg" for size in SIZE_IDS for bound in ("min", "max")
        ]
        return [self[name] for name in names]

    @property
    def profile_fields(self):
        names = {field.name for field in self.diaper_brand_fields}
        return [self[name] for name in self.fields if name not in names]
