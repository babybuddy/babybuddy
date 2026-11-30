"""Authorized persistence boundary and translated milestone projection."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone
from django.utils.translation import gettext as _
from core.models import Child, MilestoneAchievement
from dashboard.workspace.catalog import require_active
from .custom import catalog_for
from .domain import calendar_window, project


def can_view(user):
    return user.has_perm("core.view_child") and user.has_perm(
        "core.view_milestoneachievement"
    )


def permissions(user):
    return {
        "can_mark": all(
            user.has_perm(f"core.{action}_milestoneachievement")
            for action in ("add", "change")
        ),
        "can_clear": user.has_perm("core.delete_milestoneachievement"),
    }


def require_child(user, child_id):
    require_active(user)
    if not can_view(user):
        raise PermissionDenied
    return Child.objects.get(pk=child_id)


def validate_day(day):
    if not 1901 <= day.year <= 9997:
        raise ValidationError(_("Choose a date between 1901 and 9997."))


def listing(user, child_id, day):
    validate_day(day)
    child = require_child(user, child_id)
    observations = dict(
        MilestoneAchievement.objects.filter(child=child).values_list(
            "code", "achieved_on"
        )
    )
    catalog, sources, descriptions = catalog_for(user)
    by_code = {item.code: item for item in catalog}
    rows = project(catalog, child.birth_date, day, observations)
    for row in rows:
        item = by_code[row["code"]]
        row.update(
            text=str(item.text),
            description=descriptions.get(item.code, ""),
            source=str(sources[item.source]["name"]),
            source_url=sources[item.source]["url"],
            reference_type=item.reference_type,
        )
    start, end = calendar_window(day)
    return {
        "items": rows,
        "window_start": start,
        "window_end": end,
        "birth_date": child.birth_date,
        "selected_day": day,
        **permissions(user),
    }


def record(user, child_id, code, day, achieved):
    child = require_child(user, child_id)
    if not permissions(user)["can_mark" if achieved else "can_clear"]:
        raise PermissionDenied
    catalog = catalog_for(user)[0]
    if code not in {item.code for item in catalog}:
        raise ValidationError(_("Unknown developmental milestone."))
    if achieved:
        validate_observation_date(child, day)
        MilestoneAchievement.objects.update_or_create(
            child=child, code=code, defaults={"achieved_on": day}
        )
    else:
        MilestoneAchievement.objects.filter(child=child, code=code).delete()


def validate_observation_date(child, day):
    if day is None:
        raise ValidationError(
            {"achieved_on": _("Choose when this milestone was first seen.")}
        )
    validate_day(day)
    if not child.birth_date <= day <= timezone.localdate():
        raise ValidationError(
            {"achieved_on": _("Choose an observation date from birth through today.")}
        )
