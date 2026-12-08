"""Authorized detail snapshots for illustrated care reports."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from django.utils import timezone
from core.models import DiaperChange, Pumping
from careplans.queries import upcoming


def enrich_story(user, child, snapshot, permissions, zone):
    tz = ZoneInfo(zone)
    lower = datetime.combine(date.fromisoformat(snapshot["start"]), time.min, tz)
    upper = datetime.combine(
        date.fromisoformat(snapshot["end"]) + timedelta(days=1), time.min, tz
    )
    story = {"diapers": [], "pumping": [], "doses": [], "events": []}
    for name, model, field, columns, permission in (
        (
            "diapers",
            DiaperChange,
            "time",
            ("wet", "solid", "rash_cream", "rash_severity"),
            "core.view_diaperchange",
        ),
        (
            "pumping",
            Pumping,
            "start",
            ("amount", "amount_unit"),
            "core.view_pumping",
        ),
    ):
        if user.has_perm(permission):
            story[name] = list(
                model.objects.filter(
                    child=child, **{f"{field}__gte": lower, f"{field}__lt": upper}
                ).values(*columns)
            )
            if story[name] and permission not in permissions:
                permissions.append(permission)
    with timezone.override(tz):
        now = min(timezone.now(), upper)
        agenda = {"doses": [], "events": []}
        cursor = lower
        while cursor < now:
            stop = min(cursor + timedelta(days=31), now)
            part = upcoming(user, child.pk, now, begin=cursor, end=stop)
            for name in agenda:
                agenda[name].extend(part[name])
            cursor = stop
    story["doses"] = [
        {
            key: item.get(key)
            for key in (
                "id",
                "title",
                "at",
                "detail",
                "status",
                "treatment_id",
                "taken_at",
            )
        }
        for item in agenda["doses"]
    ]
    story["events"] = [
        {key: item[key] for key in ("title", "at", "detail")}
        for item in agenda["events"]
    ]
    if story["doses"]:
        for permission in (
            "core.view_medication",
            "careplans.view_medicationtreatment",
        ):
            if permission not in permissions:
                permissions.append(permission)
    if story["events"] and "careplans.view_calendarevent" not in permissions:
        permissions.append("careplans.view_calendarevent")
    snapshot["story"] = story
