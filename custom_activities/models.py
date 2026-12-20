"""Persistent catalog and realizations, separate from native care records."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class ActivityCategory(models.Model):
    name = models.CharField(_("Name"), max_length=120)
    name_key = models.CharField(max_length=120, unique=True, editable=False)
    description = models.TextField(_("Description"), blank=True)
    icon = models.CharField(_("Icon"), max_length=64, blank=True)
    archived = models.BooleanField(default=False)
    version = models.PositiveIntegerField(default=1)


class DevelopmentArea(models.Model):
    name = models.CharField(_("Name"), max_length=120)
    name_key = models.CharField(max_length=120, unique=True, editable=False)
    description = models.TextField(_("Description"), blank=True)
    icon = models.CharField(_("Icon"), max_length=64, blank=True)
    archived = models.BooleanField(default=False)
    version = models.PositiveIntegerField(default=1)


class ActivityDefinition(models.Model):
    category = models.ForeignKey(ActivityCategory, on_delete=models.PROTECT)
    name = models.CharField(_("Name"), max_length=120)
    name_key = models.CharField(max_length=120, editable=False)
    archived = models.BooleanField(default=False)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["category", "name_key"], name="custom_activity_category_name"
            )
        ]


class ActivityRevision(models.Model):
    definition = models.ForeignKey(ActivityDefinition, on_delete=models.PROTECT)
    number = models.PositiveIntegerField()
    category = models.ForeignKey(ActivityCategory, on_delete=models.PROTECT)
    name = models.CharField(max_length=120)
    category_name = models.CharField(max_length=120)
    areas = models.ManyToManyField(DevelopmentArea)
    area_snapshot = models.JSONField(default=list)
    guidance = models.JSONField(default=dict)
    fields = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["definition", "number"], name="custom_activity_revision_number"
            )
        ]


class ActivityEntry(models.Model):
    revision = models.ForeignKey(ActivityRevision, on_delete=models.PROTECT)
    child = models.ForeignKey("core.Child", on_delete=models.CASCADE)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL
    )
    request_id = models.UUIDField(unique=True)
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    answers = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        indexes = [models.Index(fields=["child", "started_at"])]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ended_at__isnull=True)
                | models.Q(ended_at__gte=models.F("started_at")),
                name="custom_activity_ordered_times",
            )
        ]


class WeeklySchedule(models.Model):
    child = models.ForeignKey("core.Child", on_delete=models.CASCADE)
    definition = models.ForeignKey(ActivityDefinition, on_delete=models.CASCADE)
    paused = models.BooleanField(default=False)
    weekdays = models.JSONField(default=list)
    at = models.TimeField()
    zone = models.CharField(max_length=100)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["child", "definition"], name="weekly_child_activity"
            )
        ]


class ScheduledOccurrence(models.Model):
    schedule = models.ForeignKey(WeeklySchedule, on_delete=models.CASCADE)
    day = models.DateField()
    planned_at = models.DateTimeField()
    entry = models.OneToOneField(ActivityEntry, null=True, on_delete=models.SET_NULL)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["schedule", "day"], name="weekly_activity_day"
            )
        ]
