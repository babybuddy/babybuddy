"""Tag organization and validated form eligibility."""

from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

FORM_CHOICES = (
    ("feeding", _("Feedings")),
    ("pumping", _("Pumping")),
    ("diaperchange", _("Diaper changes")),
    ("medication", _("Medication")),
    ("temperature", _("Temperature")),
    ("note", _("Notes")),
    ("sleep", _("Sleep")),
    ("tummytime", _("Tummy time")),
    ("weight", _("Weight")),
    ("height", _("Height")),
    ("headcircumference", _("Head circumference")),
    ("bmi", _("BMI")),
)


def validate_form_types(value):
    valid = {key for key, _ in FORM_CHOICES}
    if not isinstance(value, list) or any(
        not isinstance(item, str) or item not in valid for item in value
    ):
        raise ValidationError(_("Select valid forms for this category."))


def applies_to(form_types, model_name):
    return not form_types or not model_name or model_name in form_types


class TagCategory(models.Model):
    name = models.CharField(_("Name"), max_length=100, unique=True)
    form_types = models.JSONField(
        _("Use in forms"), default=list, blank=True, validators=[validate_form_types]
    )
    created_at = models.DateTimeField(_("Created"), auto_now_add=True)

    class Meta:
        ordering = ["name", "pk"]
        verbose_name = _("Tag category")
        verbose_name_plural = _("Tag categories")

    def __str__(self):
        return self.name
