from datetime import datetime, time, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.db import transaction
from django.utils import timezone

from core.models import Child
from . import services
from .domain import ActivityConflict, InvalidActivity
from .models import (
    ActivityDefinition,
    ActivityRevision,
    ScheduledOccurrence,
    WeeklySchedule,
)


def zone_for(name):
    try:
        return ZoneInfo(name)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise InvalidActivity("Invalid time zone.") from exc


def next_slot(today, weekdays, at, zone, handled):
    # Keep today's pending activity visible even after its scheduled time.
    for offset in range(int(handled), 8):
        day = today + timedelta(days=offset)
        if day.weekday() in weekdays:
            return datetime.combine(day, at, zone)
    return None


def authorize(user):
    services.require(user, "entries", "view")
    services.require(user, "definitions", "view")


def agenda(user, child_id):
    authorize(user)
    now = timezone.now()
    rows = WeeklySchedule.objects.filter(
        child_id=child_id,
        definition__archived=False,
        definition__category__archived=False,
    )
    handled = set(
        ScheduledOccurrence.objects.filter(
            schedule__child_id=child_id, day__gte=now.date() - timedelta(days=1)
        ).values_list("schedule_id", "day")
    )
    result = []
    for row in rows:
        zone = zone_for(row.zone)
        today = now.astimezone(zone).date()
        slot = (
            None
            if row.paused
            else next_slot(
                today, row.weekdays, row.at, zone, (row.pk, today) in handled
            )
        )
        result.append(
            dict(
                definition_id=row.definition_id,
                weekdays=row.weekdays,
                at=row.at.strftime("%H:%M"),
                zone=row.zone,
                version=row.version,
                planned_at=slot,
                today=bool(slot and slot.date() == today),
            )
        )
    return result


@transaction.atomic
def save(user, child_id, definition_id, weekdays, at, zone, version, paused=False):
    authorize(user)
    services.require(user, "definitions", "change")
    zone_for(zone)
    definition = ActivityDefinition.objects.select_for_update().get(
        pk=definition_id, archived=False, category__archived=False
    )
    row = WeeklySchedule.objects.filter(
        child_id=child_id, definition=definition
    ).first()
    if (row.version if row else 0) != version:
        raise ActivityConflict("Schedule changed.")
    Child.objects.get(pk=child_id)
    WeeklySchedule.objects.update_or_create(
        child_id=child_id,
        definition=definition,
        defaults=dict(
            paused=paused,
            weekdays=sorted(set(weekdays)),
            at=time.fromisoformat(at),
            zone=zone,
            version=version + 1,
        ),
    )


@transaction.atomic
def handle(user, child_id, definition_id, version, planned_at, action):
    authorize(user)
    services.require(user, "entries", "add")
    row = WeeklySchedule.objects.select_for_update().get(
        child_id=child_id,
        definition_id=definition_id,
        version=version,
        paused=False,
        definition__archived=False,
        definition__category__archived=False,
    )
    now = timezone.now()
    zone = zone_for(row.zone)
    day = now.astimezone(zone).date()
    if (
        day.weekday() not in row.weekdays
        or datetime.combine(day, row.at, zone).timestamp() != planned_at.timestamp()
    ):
        raise ActivityConflict("Schedule changed.")
    occurrence, created = ScheduledOccurrence.objects.get_or_create(
        schedule=row, day=day, defaults={"planned_at": planned_at}
    )
    if not created:
        if bool(occurrence.entry_id) != (action == "start"):
            raise ActivityConflict("Already handled.")
        return occurrence.entry_id
    if action == "start":
        revision = ActivityRevision.objects.get(
            definition_id=definition_id, number=row.definition.version
        )
        occurrence.entry_id = services.start(
            user,
            dict(
                child_id=child_id,
                revision_id=revision.pk,
                started_at=now,
                request_id=uuid4(),
            ),
        )["id"]
        occurrence.save(update_fields=["entry"])
    return occurrence.entry_id
