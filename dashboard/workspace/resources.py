"""Permission-aware use cases shared by the workspace endpoints."""

from datetime import datetime
from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import formats, timezone
from django.utils.translation import gettext as _
from babybuddy import forms as account_forms
from core import forms, models
from dashboard.read_model import SOURCES, record_data
from . import attachments
from .catalog import RESOURCES, allowed, require_active, resolve
from .form_projection import form_errors, project_form


class InvalidForm(Exception):
    def __init__(self, errors):
        self.errors = errors


def build_form(
    user,
    resource,
    instance=None,
    values=None,
    files=None,
    child_id=None,
    timer_id=None,
    bottle=False,
):
    form_class = resource.form
    if resource.kind == "users" and instance is None:
        form_class = account_forms.UserAddForm
    if bottle and resource.kind == "feedings" and instance is None:
        form_class = forms.BottleFeedingForm
    kwargs = {"instance": instance, "initial": {}}
    if child_id:
        kwargs["initial"]["child"] = child_id
    if issubclass(form_class, forms.CoreModelForm):
        kwargs["user"] = user
        if timer_id:
            if instance is not None or resource.kind not in (
                "feedings",
                "pumping",
                "sleep",
                "tummy-times",
            ):
                raise ValidationError(_("This activity cannot consume a timer."))
            timer = models.Timer.objects.get(pk=timer_id)
            if not timer.can_be_consumed_by(user) or not user.has_perm(
                "core.view_timer"
            ):
                raise PermissionDenied
            kwargs["timer"] = timer_id
            if timer.child_id:
                kwargs["initial"]["child"] = timer.child_id
    if values is not None:
        kwargs.update(data=values, files=files)
    return form_class(**kwargs)


def entry(user, kind, pk=None, child_id=None, timer_id=None, bottle=False):
    resource = resolve(user, kind, "view" if pk else "add")
    instance = resource.model.objects.get(pk=pk) if pk else None
    form = build_form(
        user, resource, instance, child_id=child_id, timer_id=timer_id, bottle=bottle
    )
    return {
        "attachments": (
            attachments.output(instance) if kind == "notes" and instance else []
        ),
        "instants": {
            field.name: getattr(instance, field.name).isoformat()
            for field in resource.model._meta.fields
            if instance is not None
            and field.get_internal_type() == "DateTimeField"
            and getattr(instance, field.name) is not None
        },
        "uploads_enabled": settings.BABY_BUDDY["ALLOW_UPLOADS"],
        "id": pk,
        "kind": kind,
        "label": str(instance) if instance else str(resource.model._meta.verbose_name),
        "fields": project_form(form),
        "can_change": (
            allowed(user, resource, "change") if pk else allowed(user, resource, "add")
        ),
        "can_delete": bool(pk and allowed(user, resource, "delete")),
        "can_convert": bool(
            kind == "timers" and instance and instance.can_be_consumed_by(user)
        ),
        "active": bool(getattr(instance, "active", False)),
        "start_at": (
            instance.start.isoformat() if kind == "timers" and instance else None
        ),
    }


@transaction.atomic
def save_entry(
    user,
    kind,
    values,
    pk=None,
    files=None,
    timer_id=None,
    bottle=False,
    uploads=None,
    remove_attachments=None,
):
    resource = resolve(user, kind, "change" if pk else "add")
    instance = resource.model.objects.select_for_update().get(pk=pk) if pk else None
    uploads, remove_attachments = uploads or [], remove_attachments or []
    if kind != "notes" and (uploads or remove_attachments):
        raise ValidationError(_("Attachments are only supported for notes."))
    attachments.validate_uploads(
        uploads, (files or {}).values() if kind == "notes" else ()
    )
    attachments.validate_removals(instance, remove_attachments)
    form = build_form(
        user, resource, instance, values, files, timer_id=timer_id, bottle=bottle
    )
    unknown = set(values) - set(form.fields) - {f"{name}-clear" for name in form.fields}
    if unknown:
        raise InvalidForm({"__all__": [str(_("Unexpected form fields."))]})
    if not form.is_valid():
        raise InvalidForm(form_errors(form))
    try:
        saved = form.save()
    except ValidationError as error:
        raise InvalidForm(
            getattr(error, "message_dict", {"__all__": error.messages})
        ) from error
    if kind == "notes":
        attachments.persist(saved, uploads, remove_attachments)
    return {"id": saved.pk, "kind": kind}


@transaction.atomic
def delete_entry(user, kind, pk, confirmation):
    resource = resolve(user, kind, "delete")
    instance = resource.model.objects.select_for_update().get(pk=pk)
    if (
        kind == "incident-types"
        and models.Incident.objects.filter(situation=instance).exists()
    ):
        raise ValidationError(
            _("This situation has recorded incidents and cannot be deleted.")
        )
    if kind == "children" and confirmation != str(instance):
        raise InvalidForm(
            {"confirmation": [str(_("The confirmation does not match."))]}
        )
    instance.delete()
    return {"ok": True}


def filtered_query(resource, child_id=None, search=""):
    query = resource.model.objects.all()
    names = {field.name for field in resource.model._meta.fields}
    if child_id and "child" in names:
        query = query.filter(child_id=child_id)
    if search:
        keys = resource.search or tuple(
            name for name in ("notes", "name") if name in names
        )
        if "child" in names:
            keys += ("child__first_name", "child__last_name")
        condition = Q()
        for name in keys:
            condition |= Q(**{f"{name}__icontains": search})
        if search.isdigit():
            condition |= Q(pk=int(search))
        query = query.filter(condition) if condition else query.none()
    return query.order_by(f"-{resource.timestamp}", "-pk")


def row_data(user, resource, row):
    value = getattr(row, resource.timestamp)
    at = value.isoformat()
    if resource.kind == "weight" and row.measured_time is not None:
        at = datetime.combine(value, row.measured_time).isoformat()
    child = str(row.child) if hasattr(row, "child") and row.child else ""
    summary = str(row)
    if resource.kind == "users":
        summary = f"{row.get_full_name()} · {row.email}".strip(" ·")
    source = next((item for item in SOURCES if item[0] == resource.kind), None)
    facts = (
        record_data(row, *[source[index] for index in (0, 2, 3)], user=user)
        if source
        else {}
    )
    return {
        "details": facts.get("details", []),
        "duration_seconds": facts.get("duration_seconds", 0),
        "tags": facts.get("tags", []),
        "notes": facts.get("notes", ""),
        "owner": row.user_username if resource.kind == "timers" else "",
        "id": row.pk,
        "kind": resource.kind,
        "label": str(resource.model._meta.verbose_name),
        "name": str(row),
        "child": child,
        "at": at,
        "summary": summary,
        "can_change": allowed(user, resource, "change"),
        "can_delete": allowed(user, resource, "delete"),
        "active": bool(getattr(row, "active", False)),
    }


def entries(user, kind, page=1, child_id=None, search=""):
    resource = resolve(user, kind, "view")
    query = filtered_query(resource, child_id, search)
    count = query.count()
    size = user.settings.pagination_count or max(count, 1)
    return {
        "count": count,
        "page": page,
        "page_size": size,
        "rows": [
            row_data(user, resource, row)
            for row in query[(page - 1) * size : page * size]
        ],
    }


def history(user, page=1, child_id=None, search="", kind="", tag_id=None):
    require_active(user)
    if not user.has_perm("core.view_child"):
        raise PermissionDenied
    records, count = [], 0
    size = user.settings.pagination_count
    for source_kind, model, timestamp, route in SOURCES:
        if kind and kind != source_kind:
            continue
        resource = next(r for r in RESOURCES if r.kind == source_kind)
        if not allowed(user, resource, "view"):
            continue
        query = filtered_query(resource, child_id, search)
        if tag_id:
            if not user.has_perm("core.view_tag"):
                raise PermissionDenied
            query = query.filter(tags__pk=tag_id)
        count += query.count()
        records.extend(
            record_data(
                row,
                source_kind,
                timestamp,
                route,
                allowed(user, resource, "change"),
                user=user,
            )
            for row in query.prefetch_related("tags")[: page * size if size else None]
        )
    records.sort(
        key=lambda row: (datetime.fromisoformat(row["at"]), row["id"]), reverse=True
    )
    size = size or max(count, 1)
    return {
        "count": count,
        "page": page,
        "page_size": size,
        "records": records[(page - 1) * size : page * size],
    }


@transaction.atomic
def restart_timer(user, pk):
    resource = resolve(user, "timers", "change")
    timer = resource.model.objects.select_for_update().get(pk=pk)
    timer.restart()
    return {"id": timer.pk, "kind": "timers"}
