"""Reusable countdowns, independently of the legacy elapsed-time timers."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class CountdownPreset(models.Model):
    reason = models.CharField(_("Reason"), max_length=255)
    duration_seconds = models.PositiveIntegerField()
    active = models.BooleanField(default=True)
    version = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    duration_seconds__gte=60, duration_seconds__lte=86400
                ),
                name="countdown_preset_duration",
            )
        ]


class CountdownActivity(models.Model):
    preset = models.ForeignKey(CountdownPreset, on_delete=models.PROTECT)
    child = models.ForeignKey("core.Child", on_delete=models.CASCADE)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="countdowns_started",
    )
    request_id = models.UUIDField(unique=True)
    reason = models.CharField(max_length=255)
    duration_seconds = models.PositiveIntegerField()
    started_at = models.DateTimeField()
    due_at = models.DateTimeField()
    status = models.CharField(max_length=10, default="running")
    ended_at = models.DateTimeField(null=True)
    finalized_at = models.DateTimeField(null=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="countdowns_cancelled",
    )
    notes = models.TextField(blank=True)
    notes_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="countdowns_annotated",
    )
    notes_at = models.DateTimeField(null=True)
    version = models.PositiveIntegerField(default=1)
    notification_status = models.CharField(max_length=16, default="pending")

    class Meta:
        indexes = [
            models.Index(fields=["status", "due_at"]),
            models.Index(fields=["child", "started_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    duration_seconds__gte=60,
                    duration_seconds__lte=86400,
                    due_at__gt=models.F("started_at"),
                ),
                name="countdown_positive_duration",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        status="running",
                        ended_at__isnull=True,
                        finalized_at__isnull=True,
                        cancelled_by__isnull=True,
                    )
                    | (
                        models.Q(
                            status="completed",
                            ended_at=models.F("due_at"),
                            finalized_at__gte=models.F("ended_at"),
                            cancelled_by__isnull=True,
                            ended_at__isnull=False,
                            finalized_at__isnull=False,
                        )
                    )
                    | (
                        models.Q(
                            status="cancelled",
                            ended_at__gte=models.F("started_at"),
                            ended_at__lt=models.F("due_at"),
                            finalized_at__gte=models.F("ended_at"),
                            ended_at__isnull=False,
                            finalized_at__isnull=False,
                        )
                    )
                ),
                name="countdown_state_consistent",
            ),
        ]
