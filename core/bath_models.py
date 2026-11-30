"""Point-in-time bath records without timers or duration."""

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from taggit.managers import TaggableManager


class Bath(models.Model):
    model_name = "bath"

    child = models.ForeignKey(
        "core.Child", on_delete=models.CASCADE, verbose_name=_("Child")
    )
    time = models.DateTimeField(_("Occurred at"), default=timezone.now)
    notes = models.TextField(_("Notes"), blank=True)
    tags = TaggableManager(blank=True, through="core.Tagged")

    class Meta:
        ordering = ["-time", "-pk"]
        verbose_name = _("Bath")
        verbose_name_plural = _("Baths")
        indexes = [models.Index(fields=["child", "-time"], name="bath_child_time_idx")]

    def __str__(self):
        return str(_("Bath"))

    def clean(self):
        if self.time and self.time > timezone.now():
            raise ValidationError({"time": _("Date/time can not be in the future.")})
