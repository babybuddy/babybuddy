"""Authorized catalog and realization use cases shared by web and mobile."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.translation import gettext as _
from core.models import Child
from dashboard.workspace.catalog import require_active
from .domain import (
    ActivityConflict,
    ActivityPeriod,
    normalized_name,
    validate_answers,
    validate_fields,
    validate_age_range,
)
from .models import (
    ActivityCategory,
    DevelopmentArea,
    ActivityDefinition,
    ActivityRevision,
    ActivityEntry,
)

CATALOG_MODELS = {"categories": ActivityCategory, "areas": DevelopmentArea}
MODELS = {**CATALOG_MODELS, "definitions": ActivityDefinition, "entries": ActivityEntry}


def capabilities(user):
    require_active(user)
    return {
        kind: {
            action: user.has_perm(
                f"custom_activities.{action}_{model._meta.model_name}"
            )
            and (kind != "entries" or user.has_perm("core.view_child"))
            for action in ("view", "add", "change", "delete")
        }
        for kind, model in MODELS.items()
    }


def require(user, kind, action):
    if not capabilities(user)[kind][action]:
        raise PermissionDenied


def category_data(row):
    return {
        "id": row.pk,
        "name": row.name,
        "description": row.description,
        "icon": row.icon,
        "archived": row.archived,
        "version": row.version,
    }


def definition_data(revision):
    definition = revision.definition
    return {
        "id": definition.pk,
        "version": definition.version,
        "revision_id": revision.pk,
        "name": definition.name,
        "category_id": definition.category_id,
        "category_name": definition.category.name,
        "archived": definition.archived,
        "category_archived": definition.category.archived,
        "areas": revision.area_snapshot,
        "guidance": revision.guidance,
        "fields": revision.fields,
    }


def entry_data(row):
    return {
        "id": row.pk,
        "definition_id": row.revision.definition_id,
        "revision_id": row.revision_id,
        "name": row.revision.name,
        "category_id": row.revision.category_id,
        "category_name": row.revision.category_name,
        "child_id": row.child_id,
        "child_name": str(row.child),
        "started_at": row.started_at,
        "ended_at": row.ended_at,
        "duration_seconds": (
            ActivityPeriod(row.started_at, row.ended_at).duration.total_seconds()
            if row.ended_at
            else None
        ),
        "notes": row.notes,
        "answers": row.answers,
        "fields": row.revision.fields,
        "areas": row.revision.area_snapshot,
        "version": row.version,
    }


def catalog(user):
    permissions = capabilities(user)
    if not any(value["view"] for value in permissions.values()):
        raise PermissionDenied
    result = {
        "permissions": permissions,
        "categories": [],
        "areas": [],
        "definitions": [],
    }
    for kind, model in CATALOG_MODELS.items():
        if permissions[kind]["view"] or permissions["definitions"]["view"]:
            result[kind] = [
                category_data(row) for row in model.objects.order_by("name", "pk")
            ]
    if permissions["definitions"]["view"]:
        revisions = ActivityRevision.objects.filter(
            number=F("definition__version")
        ).select_related("definition__category")
        result["definitions"] = [
            definition_data(row) for row in revisions.order_by("definition__name", "pk")
        ]
    return result


def _update(model, row, version, values):
    from audit.recording import audited_update

    if not audited_update(
        model.objects.filter(pk=row.pk, version=version), **values, version=version + 1
    ):
        raise ActivityConflict("This record changed. Reload before saving.")
    row.refresh_from_db()
    return row


def save_classification(user, kind, values, pk=None):
    require(user, kind, "change" if pk else "add")
    values = dict(values)
    version = values.pop("version")
    values["name"] = values["name"].strip()
    values["name_key"] = normalized_name(values["name"])
    model = CATALOG_MODELS[kind]
    with transaction.atomic():
        row = model.objects.get(pk=pk) if pk else None
        if row:
            row = _update(model, row, version, values)
        else:
            row = model.objects.create(**values)
    return category_data(row)


def save_definition(user, values, pk=None):
    require(user, "definitions", "change" if pk else "add")
    require(user, "categories", "view")
    require(user, "areas", "view")
    validate_fields(values["fields"])
    validate_age_range(
        values["guidance"]["minimum_age"], values["guidance"]["maximum_age"]
    )
    key = normalized_name(values["name"])
    with transaction.atomic():
        category = ActivityCategory.objects.get(pk=values["category_id"])
        areas = list(DevelopmentArea.objects.filter(pk__in=values["area_ids"]))
        if len(areas) != len(set(values["area_ids"])):
            raise ValidationError(_("Select valid development areas."))
        row = ActivityDefinition.objects.get(pk=pk) if pk else None
        previous = (
            ActivityRevision.objects.get(definition=row, number=row.version)
            if row
            else None
        )
        if category.archived and (row is None or row.category_id != category.pk):
            raise ValidationError(_("This category is archived."))
        previous_areas = (
            {area["id"] for area in previous.area_snapshot} if previous else set()
        )
        if any(area.archived and area.pk not in previous_areas for area in areas):
            raise ValidationError(_("This development area is archived."))
        data = {
            "name": values["name"].strip(),
            "name_key": key,
            "category": category,
            "archived": values["archived"],
        }
        row = (
            _update(ActivityDefinition, row, values["version"], data)
            if row
            else ActivityDefinition.objects.create(**data)
        )
        revision = ActivityRevision.objects.create(
            definition=row,
            number=row.version,
            category=category,
            name=row.name,
            category_name=category.name,
            guidance=values["guidance"],
            fields=values["fields"],
            area_snapshot=[{"id": area.pk, "name": area.name} for area in areas],
        )
        revision.areas.set(areas)
    return definition_data(revision)


def records(user, child_id=None, page=1, status="all", definition_id=None):
    require(user, "entries", "view")
    query = ActivityEntry.objects.select_related("revision", "child").order_by(
        "-started_at", "-pk"
    )
    if child_id is not None:
        query = query.filter(child_id=child_id)
    if definition_id is not None:
        query = query.filter(revision__definition_id=definition_id)
    if status != "all":
        query = query.filter(ended_at__isnull=status == "running")
    return {
        "items": [entry_data(row) for row in query[(page - 1) * 30 : page * 30]],
        "total": query.count(),
        "page": page,
        "page_size": 30,
        "server_now": timezone.now(),
    }


def start(user, values):
    require(user, "entries", "add")
    require(user, "entries", "view")
    require(user, "definitions", "view")
    with transaction.atomic():
        existing = ActivityEntry.objects.filter(request_id=values["request_id"]).first()
        if existing:
            if (
                existing.created_by_id != user.pk
                or existing.child_id != values["child_id"]
                or existing.revision_id != values["revision_id"]
                or existing.started_at != values["started_at"]
            ):
                raise ActivityConflict("The request identity was already used.")
            return entry_data(existing)
        revision = ActivityRevision.objects.select_related("definition__category").get(
            pk=values["revision_id"]
        )
        definition = revision.definition
        if (
            definition.archived
            or definition.category.archived
            or definition.version != revision.number
        ):
            raise ActivityConflict("This activity changed or was archived. Reload it.")
        Child.objects.get(pk=values["child_id"])
        period = ActivityPeriod.start(values["started_at"], now=timezone.now())
        row = ActivityEntry.objects.create(
            revision=revision,
            child_id=values["child_id"],
            created_by=user,
            request_id=values["request_id"],
            started_at=period.started_at,
        )
    return entry_data(row)


def finish(user, pk, values):
    require(user, "entries", "change")
    require(user, "entries", "view")
    with transaction.atomic():
        row = ActivityEntry.objects.select_related("revision", "child").get(pk=pk)
        answers = validate_answers(row.revision.fields, values["answers"])
        period = ActivityPeriod(row.started_at, row.ended_at).finish(
            values["ended_at"], now=timezone.now()
        )
        if row.ended_at is not None:
            if row.notes != values["notes"] or row.answers != answers:
                raise ActivityConflict(
                    "This activity was already completed with different answers."
                )
            return entry_data(row)
        row = _update(
            ActivityEntry,
            row,
            values["version"],
            {"ended_at": period.ended_at, "notes": values["notes"], "answers": answers},
        )
    return entry_data(row)
