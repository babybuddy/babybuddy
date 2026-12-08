"""Persistent appointments; medication administrations remain in core."""

from django.db import models
from django.conf import settings
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class CalendarEvent(models.Model):
    child = models.ForeignKey(
        "core.Child", on_delete=models.CASCADE, verbose_name=_("Child")
    )
    title = models.CharField(_("Title"), max_length=255)
    start = models.DateTimeField(_("Start time"), db_index=True)
    end = models.DateTimeField(_("End time"), null=True, blank=True)
    location = models.CharField(_("Location"), max_length=255, blank=True)
    notes = models.TextField(_("Notes"), blank=True)
    cancelled = models.BooleanField(_("Cancelled"), default=False)

    class Meta:
        verbose_name = _("Calendar event")
        verbose_name_plural = _("Calendar events")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end__isnull=True)
                | models.Q(end__gt=models.F("start")),
                name="event_end_after_start",
            )
        ]

    def __str__(self):
        return self.title


class MedicationTreatment(models.Model):
    child = models.ForeignKey(
        "core.Child", on_delete=models.CASCADE, verbose_name=_("Child")
    )
    name = models.CharField(_("Medication Name"), max_length=255)
    dosage = models.DecimalField(_("Dosage"), max_digits=12, decimal_places=4)
    dosage_unit = models.CharField(
        _("Dosage Unit"),
        max_length=20,
        choices=[
            ("mg", _("MG")),
            ("ml", _("ML")),
            ("tablets", _("Tablets")),
            ("drops", _("Drops")),
        ],
    )
    instructions = models.TextField(_("Instructions"), blank=True)
    start = models.DateTimeField(_("Start time"))
    end = models.DateTimeField(_("End time"), null=True, blank=True)
    interval_minutes = models.PositiveIntegerField(
        _("Interval in minutes"), null=True, blank=True
    )
    daily_times = models.CharField(
        _("Daily times"),
        max_length=255,
        blank=True,
        help_text=_("Comma-separated times, for example 08:00, 20:00."),
    )
    time_zone = models.CharField(
        _("Time zone"), max_length=64, default=timezone.get_current_timezone_name
    )
    cancelled = models.BooleanField(_("Ended"), default=False)
    schedule_mode = models.CharField(
        _("Treatment mode"),
        max_length=16,
        default="scheduled",
        choices=[
            ("scheduled", _("Scheduled")),
            ("when_needed", _("As needed with reminders")),
            ("manual", _("Record only, without reminders")),
        ],
    )
    alerts_started_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = _("Medication treatment")
        verbose_name_plural = _("Medication treatments")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(dosage__gt=0), name="treatment_positive_dosage"
            ),
            models.CheckConstraint(
                condition=models.Q(end__isnull=True)
                | models.Q(end__gt=models.F("start")),
                name="treatment_end_after_start",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        schedule_mode="manual",
                        interval_minutes__isnull=True,
                        daily_times="",
                    )
                    | models.Q(
                        schedule_mode__in=["scheduled", "when_needed"],
                        interval_minutes__isnull=False,
                        interval_minutes__gt=0,
                        daily_times="",
                    )
                    | (
                        models.Q(
                            schedule_mode="scheduled", interval_minutes__isnull=True
                        )
                        & ~models.Q(daily_times="")
                    )
                ),
                name="treatment_mode_frequency",
            ),
        ]

    def __str__(self):
        return self.name


class DoseAdministration(models.Model):
    treatment = models.ForeignKey(MedicationTreatment, on_delete=models.PROTECT)
    scheduled_at = models.DateTimeField()
    unscheduled = models.BooleanField(default=False)
    medication = models.OneToOneField(
        "core.Medication", on_delete=models.PROTECT, null=True, blank=True
    )
    status = models.CharField(
        max_length=8,
        choices=[("given", _("Given")), ("skipped", _("Not given"))],
        default="given",
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL
    )
    recorded_at = models.DateTimeField(auto_now_add=True)
    request_key = models.UUIDField(unique=True)
    time_mode = models.CharField(max_length=8)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["treatment", "scheduled_at"],
                name="unique_treatment_administration",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status="given", medication__isnull=False)
                    | models.Q(status="skipped", medication__isnull=True)
                ),
                name="dose_status_matches_medication",
            ),
        ]
