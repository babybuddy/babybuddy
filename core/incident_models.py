"""Reusable incident situations and point-in-time child records."""

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext, gettext_lazy as _
from taggit.managers import TaggableManager


class IncidentType(models.Model):
    model_name = "incident_type"

    name = models.CharField(_("Situation"), max_length=120, unique=True)
    seed_name = models.CharField(max_length=120, blank=True, editable=False)
    created_at = models.DateTimeField(_("Created"), auto_now_add=True)

    class Meta:
        ordering = ["pk"]
        verbose_name = _("Incident situation")
        verbose_name_plural = _("Incident situations")

    def __str__(self):
        return gettext(self.name) if self.seed_name == self.name else self.name


class Incident(models.Model):
    model_name = "incident"

    child = models.ForeignKey(
        "core.Child", on_delete=models.CASCADE, verbose_name=_("Child")
    )
    situation = models.ForeignKey(
        IncidentType, on_delete=models.PROTECT, verbose_name=_("Situation")
    )
    time = models.DateTimeField(_("Time"), default=timezone.now)
    intensity = models.CharField(
        _("Intensity"),
        max_length=10,
        blank=True,
        choices=(
            ("mild", _("Mild")),
            ("moderate", _("Moderate")),
            ("severe", _("Severe")),
        ),
    )
    notes = models.TextField(_("Notes"), blank=True)
    tags = TaggableManager(blank=True, through="core.Tagged")

    class Meta:
        ordering = ["-time", "-pk"]
        verbose_name = _("Incident")
        verbose_name_plural = _("Incidents")

    def __str__(self):
        return str(self.situation)
