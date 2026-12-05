"""Historical identities deliberately do not cascade with live records."""

from django.db import models
from django.utils import timezone


class AuditEvent(models.Model):
    occurred_at = models.DateTimeField(default=timezone.now, db_index=True)
    actor_id = models.CharField(max_length=64, blank=True, db_index=True)
    actor_name = models.CharField(max_length=150, blank=True)
    source = models.CharField(max_length=32)
    app_id = models.CharField(max_length=64, blank=True)
    app_name = models.CharField(max_length=100, blank=True)
    request_id = models.UUIDField(null=True)
    action = models.CharField(max_length=32, db_index=True)
    resource = models.CharField(max_length=100, db_index=True)
    object_id = models.CharField(max_length=64, blank=True, db_index=True)
    child_id = models.CharField(max_length=64, blank=True, db_index=True)
    changes = models.JSONField(default=dict)

    class Meta:
        ordering = ["-occurred_at", "-pk"]
        default_permissions = ("view",)
        indexes = [models.Index(fields=["resource", "object_id", "-occurred_at"])]
