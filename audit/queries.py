"""Read-only administrator projection of historical data."""

from django.apps import apps
from django.core.exceptions import PermissionDenied, ValidationError, FieldDoesNotExist
from django.utils.translation import gettext_lazy as _

from babybuddy.models import access_expired
from .models import AuditEvent
from .registry import FIELDS
from . import labels  # Register verbose names with translation extraction.

ACTIONS = {
    "created": _("Record created"),
    "updated": _("Updated"),
    "deleted": _("Deleted"),
    "relations.changed": _("Relationships changed"),
    "login": _("Signed in"),
    "logout": _("Signed out"),
    "login.failed": _("Sign-in failed"),
    "app.connected": _("App connected"),
    "app.token_replaced": _("App token replaced"),
    "app.revoked": _("App access revoked"),
}


def require_administrator(user, app_session=False):
    if (
        not user.is_authenticated
        or not user.is_active
        or not user.is_staff
        or access_expired(user)
        or app_session
    ):
        raise PermissionDenied


def field_description(resource, name):
    special = {
        "password_changed": _("Password changed"),
        "credential_changed": _("Credential changed"),
        "value_changed": _("Private value changed"),
    }
    if name in special:
        return str(special[name]), "BooleanField"
    try:
        field = apps.get_model(resource)._meta.get_field(name.removesuffix("_id"))
        return str(_(str(field.verbose_name))), field.get_internal_type()
    except (LookupError, ValueError, FieldDoesNotExist):
        return str(_("Relationships")), "JSONField"


def resource_label(resource):
    try:
        return str(_(str(apps.get_model(resource)._meta.verbose_name)))
    except (LookupError, ValueError):
        return resource


def describe_change(resource, name, values):
    label, kind = field_description(resource, name)
    result = {"field": name, "label": label, "type": kind, **values}
    try:
        field = apps.get_model(resource)._meta.get_field(name.removesuffix("_id"))
        choices = dict(field.flatchoices)
        for side in ("before", "after"):
            value = values[side]
            if isinstance(value, (str, int, float, bool)) and value in choices:
                result[side + "_label"] = str(choices[value])
    except (LookupError, ValueError, FieldDoesNotExist):
        pass
    return result


def describe(event):
    return {
        "id": event.pk,
        "occurred_at": event.occurred_at,
        "actor_id": event.actor_id,
        "actor_name": event.actor_name,
        "source": event.source,
        "app_id": event.app_id,
        "app_name": event.app_name,
        "action": event.action,
        "action_label": str(ACTIONS[event.action]),
        "resource": event.resource,
        "resource_label": resource_label(event.resource),
        "object_id": event.object_id,
        "child_id": event.child_id,
        "changes": [
            describe_change(event.resource, name, values)
            for name, values in event.changes.items()
        ],
    }


def list_events(
    user,
    *,
    app_session=False,
    page=1,
    actor="",
    child_id="",
    action="",
    resource="",
    object_id="",
    since=None,
    until=None,
):
    require_administrator(user, app_session)
    if (
        page < 1
        or (since and until and since > until)
        or action
        and action not in ACTIONS
    ):
        raise ValidationError(_("Invalid audit filters."))
    query = AuditEvent.objects.all()
    if actor:
        query = query.filter(actor_name__icontains=actor)
    for key, value in (
        ("child_id", child_id),
        ("action", action),
        ("resource", resource),
        ("object_id", object_id),
    ):
        if value:
            query = query.filter(**{key: value})
    if since:
        query = query.filter(occurred_at__date__gte=since)
    if until:
        query = query.filter(occurred_at__date__lte=until)
    count = query.count()
    return {
        "count": count,
        "page": page,
        "pages": max(1, (count + 24) // 25),
        "resources": [
            {"value": value, "label": resource_label(value)} for value in FIELDS
        ],
        "events": [describe(event) for event in query[(page - 1) * 25 : page * 25]],
        "actions": [
            {"value": value, "label": str(label)} for value, label in ACTIONS.items()
        ],
    }
