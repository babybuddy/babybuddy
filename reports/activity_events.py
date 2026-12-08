"""Daily incident and custom activity series from persisted records."""

from collections import defaultdict
from datetime import datetime, time, timedelta, timezone as dt_timezone
from django.utils import timezone
from django.utils.translation import gettext as _
from .insights import figure


def daily_series(points, title, unit):
    """Aggregate stable identities while retaining historical display labels."""
    totals = defaultdict(lambda: defaultdict(float))
    labels = {}
    for key, label, day, value in points:
        labels[key] = label
        totals[key][day] += value
    days = sorted({day for values in totals.values() for day in values})
    result = figure(
        [
            {
                "type": "bar",
                "name": labels[key],
                "x": days,
                "y": [values.get(day, 0) for day in days],
            }
            for key, values in totals.items()
        ],
        title,
        unit,
    )
    result["layout"]["barmode"] = "stack"
    return result


def incidents(records):
    return daily_series(
        [
            (
                row.situation_id,
                str(row.situation),
                timezone.localdate(row.time).isoformat(),
                1,
            )
            for row in records
        ],
        _("Daily incidents by situation"),
        _("Occurrences"),
    )


def custom_activities(records, *, duration=False):
    points = []
    for row in records:
        if row.ended_at is None:
            continue
        start = timezone.localtime(row.started_at)
        end = timezone.localtime(row.ended_at)
        key = (
            row.revision.definition_id,
            row.revision.name,
            row.revision.category_name,
        )
        label = f"{row.revision.name} · {row.revision.category_name}"
        if not duration:
            points.append((key, label, start.date().isoformat(), 1))
            continue
        # Split completed intervals at local midnight; subtract in UTC across DST.
        cursor = start.astimezone(dt_timezone.utc)
        finish = end.astimezone(dt_timezone.utc)
        if cursor == finish:
            points.append((key, label, start.date().isoformat(), 0))
        while cursor < finish:
            local = timezone.localtime(cursor)
            midnight = datetime.combine(
                local.date() + timedelta(days=1), time.min, local.tzinfo
            )
            stop = min(midnight.astimezone(dt_timezone.utc), finish)
            points.append(
                (
                    key,
                    label,
                    local.date().isoformat(),
                    (stop - cursor).total_seconds() / 60,
                )
            )
            cursor = stop
    return daily_series(
        points,
        (
            _("Daily completed activity duration")
            if duration
            else _("Daily completed activities")
        ),
        _("Minutes") if duration else _("Completed activities"),
    )
