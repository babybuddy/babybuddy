"""Durable private report requests and their immutable input snapshots."""

import uuid
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class PDFReport(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    child = models.ForeignKey("core.Child", on_delete=models.CASCADE)
    days = models.PositiveSmallIntegerField()
    end_date = models.DateField()
    language = models.CharField(max_length=20)
    timezone = models.CharField(max_length=64)
    theme = models.CharField(
        max_length=16,
        default="current",
        choices=[("current", _("Current")), ("blue", _("Blue")), ("pink", _("Pink"))],
    )
    status = models.CharField(max_length=16, default="queued")
    snapshot = models.JSONField(default=dict)
    permissions = models.JSONField(default=list)
    file_name = models.CharField(max_length=160, blank=True)
    error = models.CharField(max_length=32, blank=True)
    attempt = models.UUIDField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    dispatched_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(days__gte=1, days__lte=365), name="pdf_report_period"
            ),
            models.CheckConstraint(
                condition=models.Q(theme__in=["current", "blue", "pink"]),
                name="pdf_report_theme",
            ),
        ]
        indexes = [models.Index(fields=["status", "updated_at"])]
