"""ORM adapter for snapshots and transactional audit writes."""

import json
from datetime import timedelta

from django.core.serializers.json import DjangoJSONEncoder
from django.db import connections, transaction
from django.db.models.fields.files import FieldFile

from .context import attribution
from .domain import changes_between
from .models import AuditEvent
from .registry import FIELDS, REDACTED


def snapshot(instance):
    values = {}
    for name in FIELDS[instance._meta.label_lower].split():
        value = getattr(instance, name)
        if isinstance(value, FieldFile):
            value = value.name
        if isinstance(value, timedelta):
            value = value.total_seconds()
        values[name] = value
    return json.loads(json.dumps(values, cls=DjangoJSONEncoder))


def child_identity(instance):
    if instance._meta.label_lower == "core.child":
        return str(instance.pk)
    child = getattr(instance, "child_id", None)
    for parent in ("note", "feeding", "treatment"):
        if child is None and hasattr(instance, parent + "_id"):
            child = getattr(getattr(instance, parent), "child_id", None)
    return str(child) if child is not None else ""


def write_event(
    action,
    resource,
    object_id="",
    *,
    changes=None,
    child_id="",
    using="default",
    user=None,
    request=None,
):
    return AuditEvent.objects.using(using).create(
        action=action,
        resource=resource,
        object_id=str(object_id),
        child_id=child_id,
        changes=changes or {},
        **attribution(user=user, request=request),
    )


def record_change(instance, before, after, *, action, using, previous=None):
    label = instance._meta.label_lower
    changes = changes_between(before, after)
    secret = REDACTED.get(label)
    if (
        secret
        and previous is not None
        and getattr(previous, secret[0]) != getattr(instance, secret[0])
    ):
        changes[secret[1]] = {"before": None, "after": True}
        if label == "babybuddy.connectedapp":
            action = "app.token_replaced"
    if label == "babybuddy.connectedapp":
        if action == "created":
            action = "app.connected"
        elif (
            action == "updated" and "revoked_at" in changes and after.get("revoked_at")
        ):
            action = "app.revoked"
    if changes or action in ("created", "deleted"):
        write_event(
            action,
            label,
            instance.pk,
            changes=changes,
            child_id=child_identity(instance),
            using=using,
        )


def previous_instance(sender, pk, using):
    query = sender._default_manager.using(using)
    if connections[using].in_atomic_block:
        query = query.select_for_update()
    return query.filter(pk=pk).first()


def audited_update(query, **values):
    """Preserve conditional updates and F expressions while capturing every row."""
    using = query.db
    with transaction.atomic(using=using):
        previous = list(query.select_for_update())
        changed = query.update(**values)
        for before in previous:
            after = query.model._default_manager.using(using).get(pk=before.pk)
            record_change(
                after,
                snapshot(before),
                snapshot(after),
                action="updated",
                using=using,
                previous=before,
            )
        return changed
