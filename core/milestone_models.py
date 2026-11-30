"""Persistent observations, kept separate from the versioned reference catalog."""

import uuid
from django.core.validators import MinValueValidator, MaxValueValidator, URLValidator
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _


class MilestoneAchievement(models.Model):
    model_name = "milestone_achievement"

    child = models.ForeignKey("core.Child", on_delete=models.CASCADE)
    code = models.CharField(max_length=80)
    achieved_on = models.DateField(_("Achieved on"))

    class Meta:
        verbose_name = _("Milestone achievement")
        verbose_name_plural = _("Milestone achievements")
        constraints = [
            models.UniqueConstraint(
                fields=["child", "code"], name="unique_child_milestone"
            )
        ]


class DevelopmentalMilestone(models.Model):
    model_name = "developmental_milestone"

    """User-authored reference shared by children; observations remain separate."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Milestone name"), max_length=200)
    description = models.TextField(_("Description"), blank=True, max_length=4000)
    minimum_months = models.DecimalField(
        _("Expected from (months)"),
        max_digits=4,
        decimal_places=1,
        validators=[MinValueValidator(0), MaxValueValidator(216)],
        help_text=_("Age since birth, in months. For example: 6."),
    )
    maximum_months = models.DecimalField(
        _("Expected through (months)"),
        max_digits=4,
        decimal_places=1,
        validators=[MinValueValidator(0), MaxValueValidator(216)],
    )
    source_name = models.CharField(_("Source name"), max_length=200, blank=True)
    source_url = models.URLField(
        _("Source link"),
        max_length=500,
        blank=True,
        validators=[URLValidator(schemes=["http", "https"])],
    )

    class Meta:
        verbose_name = _("Custom developmental milestone")
        verbose_name_plural = _("Custom developmental milestones")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    minimum_months__gte=0,
                    maximum_months__lte=216,
                    maximum_months__gte=models.F("minimum_months"),
                ),
                name="valid_milestone_age_range",
            )
        ]

    def clean(self):
        if (
            self.minimum_months is not None
            and self.maximum_months is not None
            and self.maximum_months < self.minimum_months
        ):
            raise ValidationError(
                {
                    "maximum_months": _(
                        "The end age must be equal to or later than the start age."
                    )
                }
            )
