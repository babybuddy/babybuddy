"""Inventory belongs to the existing child and diaper change records."""

from django.conf import settings
from django.db import models
from django.core.validators import MaxValueValidator
from django.utils import timezone
from .diaper_inventory import SIZE_IDS

SIZE_CHOICES = tuple((value, value) for value in SIZE_IDS)


class DiaperProfile(models.Model):
    child = models.OneToOneField(
        "core.Child", on_delete=models.CASCADE, related_name="diaper_profile"
    )
    current_size = models.CharField(max_length=7, choices=SIZE_CHOICES)
    alert_days = models.PositiveSmallIntegerField(
        default=3, validators=[MaxValueValidator(365)]
    )
    activated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(current_size__in=SIZE_IDS),
                name="diaper_profile_valid_size",
            ),
            models.CheckConstraint(
                condition=models.Q(alert_days__lte=365), name="diaper_alert_days_limit"
            ),
        ]


class DiaperSizeHistory(models.Model):
    child = models.ForeignKey(
        "core.Child", on_delete=models.CASCADE, related_name="diaper_sizes"
    )
    size = models.CharField(max_length=7, choices=SIZE_CHOICES)
    changed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-changed_at", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(size__in=SIZE_IDS), name="diaper_history_valid_size"
            )
        ]


class DiaperStock(models.Model):
    child = models.ForeignKey(
        "core.Child", on_delete=models.CASCADE, related_name="diaper_stocks"
    )
    size = models.CharField(max_length=7, choices=SIZE_CHOICES)
    balance = models.IntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["child", "size"], name="unique_child_diaper_size"
            ),
            models.CheckConstraint(
                condition=models.Q(size__in=SIZE_IDS), name="diaper_stock_valid_size"
            ),
        ]


class DiaperStockMovement(models.Model):
    stock = models.ForeignKey(
        DiaperStock, on_delete=models.CASCADE, related_name="movements"
    )
    delta = models.IntegerField()
    reason = models.CharField(max_length=16)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL
    )
    change_id_snapshot = models.PositiveIntegerField(null=True)


class DiaperInventoryAlert(models.Model):
    child = models.OneToOneField("core.Child", on_delete=models.CASCADE)
    status = models.CharField(max_length=16, default="ok")
    size = models.CharField(max_length=7, blank=True)
    revision = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(default=timezone.now)
