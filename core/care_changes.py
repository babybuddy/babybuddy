"""Invalidate care reads after committed ORM writes, regardless of HTTP entry point."""

import uuid
from django.apps import apps
from django.db import transaction
from django.db.models.signals import post_save, post_delete
from .change_models import CareChangeRevision

RESOURCES = ("child", "feeding", "diaperchange", "timer")


def changed(sender, instance, using="default", raw=False, **kwargs):
    if raw:
        return
    resource = sender._meta.model_name
    # No marker for rolled-back writes. UUID replacement is safe across workers;
    # clients need invalidation, not an ordered event history.
    transaction.on_commit(
        lambda: CareChangeRevision.objects.using(using).update_or_create(
            resource=resource, defaults={"revision": uuid.uuid4()}
        ),
        using=using,
    )


def connect():
    for resource in RESOURCES:
        model = apps.get_model("core", resource)
        for signal in (post_save, post_delete):
            signal.connect(
                changed, sender=model, dispatch_uid=f"care-change-{resource}"
            )
