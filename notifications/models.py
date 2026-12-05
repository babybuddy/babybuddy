"""Private device subscriptions and durable delivery outbox."""

from django.conf import settings
from django.db import models


class PushSubscription(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    endpoint = models.URLField(max_length=2048, unique=True)
    keys = models.JSONField()
    active = models.BooleanField(default=True)
    session_key = models.CharField(max_length=40)
    language = models.CharField(max_length=20, default="en")


class NotificationDelivery(models.Model):
    payload = models.JSONField(default=dict, blank=True)
    permission = models.CharField(
        max_length=100, default="countdowns.view_countdownactivity"
    )
    event_key = models.CharField(max_length=100)
    subscription = models.ForeignKey(PushSubscription, on_delete=models.CASCADE)
    activity_id = models.PositiveIntegerField()
    expires_at = models.DateTimeField()
    next_attempt_at = models.DateTimeField()
    lease_until = models.DateTimeField(null=True)
    attempts = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=16, default="pending")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event_key", "subscription"], name="unique_push_event_device"
            )
        ]
        indexes = [models.Index(fields=["status", "next_attempt_at"])]
