"""Opaque invalidation markers shared by all web worker processes."""

import uuid
from django.db import models


class CareChangeRevision(models.Model):
    resource = models.CharField(max_length=32, primary_key=True)
    revision = models.UUIDField(default=uuid.uuid4)

    class Meta:
        default_permissions = ()
