# -*- coding: utf-8 -*-
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone, timesince
from django.utils.translation import gettext as _

from core.models import (
    Bath,
    DiaperChange,
    Feeding,
    Note,
    Sleep,
    TummyTime,
    Temperature,
    Medication,
)
from core.utils import duration_string

from django.db.models import Q, F


def get_objects(date, child=None, user=None):
    """
    Create a time-sorted dictionary of all events for a child.
    :param date: a DateTime instance for the day to be summarized.
    :param child: Child instance to filter results for (no filter if `None`).
    :param user: User the timeline is rendered for. Event types the user has no
        `view` permission for are left out. All types are included if `None`.
    :returns: a list of the day's events.
    """
    min_date = date
    max_date = date.replace(hour=23, minute=59, second=59)
    events = []

    def permitted(model_name):
        return user is None or user.has_perm(f"core.view_{model_name}")

    if permitted("bath"):
        _add_baths(min_date, max_date + timedelta(seconds=1), events, child, user)
    if permitted("diaperchange"):
        _add_diaper_changes(min_date, max_date, events, child)
    if permitted("feeding"):
        _add_feedings(min_date, max_date, events, child)
    if permitted("medication"):
        _add_medication(min_date, max_date, events, child)
    if permitted("sleep"):
        _add_sleeps(min_date, max_date, events, child)
    if permitted("tummytime"):
        _add_tummy_times(min_date, max_date, events, child)
    if permitted("note"):
        _add_notes(min_date, max_date, events, child)
    if permitted("temperature"):
        _add_temperature_measurements(min_date, max_date, events, child)

    # At equal timestamps, an activity ending there sorts before an
    # instantaneous event there, which sorts before an activity starting
    # there (i.e. "finished" is always shown before "started").
    explicit_type_ordering = {"start": -1, "end": 1}
    events.sort(
        key=lambda x: (
            x["time"],
            explicit_type_ordering.get(x.get("type"), 0),
        ),
        reverse=True,
    )

    return events


def _add_tummy_times(min_date, max_date, events, child=None):
    instances = TummyTime.objects.filter(
        Q(start__range=(min_date, max_date)) | Q(end__range=(min_date, max_date))
    ).order_by("-start")
    if child:
        instances = instances.filter(child=child)
    for instance in instances:
        details = []
        if instance.milestone:
            details.append(instance.milestone)
        if instance.notes:
            details.append(instance.notes)
        edit_link = reverse("core:tummytime-update", args=[instance.id])
        if min_date <= instance.start <= max_date:
            events.append(
                {
                    "time": timezone.localtime(instance.start),
                    "event": _("%(child)s started tummy time!")
                    % {"child": instance.child.first_name},
                    "details": details,
                    "edit_link": edit_link,
                    "model_name": instance.model_name,
                    "type": "start",
                    "tags": instance.tags.all(),
                }
            )

        if min_date <= instance.end <= max_date:
            end = {
                "time": timezone.localtime(instance.end),
                "event": _("%(child)s finished tummy time.")
                % {"child": instance.child.first_name},
                "details": details,
                "edit_link": edit_link,
                "model_name": instance.model_name,
                "type": "end",
                "tags": instance.tags.all(),
            }
            if instance.duration > timedelta(seconds=0):
                end["duration"] = duration_string(instance.duration)

            events.append(end)


def _add_sleeps(min_date, max_date, events, child=None):
    instances = Sleep.objects.filter(
        Q(start__range=(min_date, max_date)) | Q(end__range=(min_date, max_date))
    ).order_by("-start")
    if child:
        instances = instances.filter(child=child)
    for instance in instances:
        details = []
        if instance.notes:
            details.append(instance.notes)
        edit_link = reverse("core:sleep-update", args=[instance.id])
        if min_date <= instance.start <= max_date:
            events.append(
                {
                    "time": timezone.localtime(instance.start),
                    "event": _("%(child)s fell asleep.")
                    % {"child": instance.child.first_name},
                    "details": details,
                    "edit_link": edit_link,
                    "model_name": instance.model_name,
                    "type": "start",
                    "tags": instance.tags.all(),
                }
            )

        if min_date <= instance.end <= max_date:
            end = {
                "time": timezone.localtime(instance.end),
                "event": _("%(child)s woke up.") % {"child": instance.child.first_name},
                "details": details,
                "edit_link": edit_link,
                "model_name": instance.model_name,
                "type": "end",
                "tags": instance.tags.all(),
            }
            if instance.duration > timedelta(seconds=0):
                end["duration"] = duration_string(instance.duration)
            events.append(end)


def _add_feedings(min_date, max_date, events, child=None):
    # Ensure first feeding has a previous.
    yesterday = min_date - timedelta(days=1)
    prev_start = None

    instances = Feeding.objects.filter(
        Q(start__range=(yesterday, max_date)) | Q(end__range=(min_date, max_date))
    ).order_by("start")
    if child:
        instances = instances.filter(child=child)
    for instance in instances:
        details = []
        if instance.notes:
            details.append(instance.notes)
        time_since_prev = None
        if prev_start:
            time_since_prev = timesince.timesince(prev_start, now=instance.start)
        prev_start = instance.start
        edit_link = reverse("core:feeding-update", args=[instance.id])
        if instance.amount:
            details.append(_("Amount") + ": " + str(instance.amount))

        base_object = {
            "time": timezone.localtime(instance.start),
            "details": details,
            "edit_link": edit_link,
            "model_name": instance.model_name,
            "tags": instance.tags.all(),
        }

        if instance.duration > timedelta(seconds=0):
            if min_date <= instance.start <= max_date:
                start_event = {
                    **base_object,
                    "event": _("%(child)s started feeding.")
                    % {"child": instance.child.first_name},
                    "time_since_prev": time_since_prev,
                    "type": "start",
                }
                events.append(start_event)

            if min_date <= instance.end <= max_date:
                end_event = {
                    **base_object,
                    "time": timezone.localtime(instance.end),
                    "event": _("%(child)s finished feeding.")
                    % {"child": instance.child.first_name},
                    "type": "end",
                    "duration": duration_string(instance.duration),
                }

                events.append(end_event)
        else:
            if min_date <= instance.start <= max_date:
                feed_event = {
                    **base_object,
                    "event": _("%(child)s had a feeding.")
                    % {"child": instance.child.first_name},
                    "time_since_prev": time_since_prev,
                }
                events.append(feed_event)


def _add_diaper_changes(min_date, max_date, events, child):
    instances = DiaperChange.objects.filter(time__range=(min_date, max_date)).order_by(
        "-time"
    )
    if child:
        instances = instances.filter(child=child)
    for instance in instances:
        contents = []
        if instance.wet:
            contents.append("💧")
        if instance.solid:
            contents.append("💩")
        events.append(
            {
                "time": timezone.localtime(instance.time),
                "event": _("%(child)s had a %(type)s diaper change.")
                % {
                    "child": instance.child.first_name,
                    "type": "".join(contents),
                },
                "edit_link": reverse("core:diaperchange-update", args=[instance.id]),
                "model_name": instance.model_name,
                "tags": instance.tags.all(),
            }
        )


def _add_medication(min_date, max_date, events, child):
    instances = (
        Medication.objects.annotate(
            db_next_dose_time=F("time") + F("next_dose_interval")
        )
        .filter(
            Q(time__range=(min_date, max_date))
            | Q(db_next_dose_time__range=(min_date, max_date))
        )
        .order_by("-time")
    )
    if child:
        instances = instances.filter(child=child)
    for instance in instances:
        details = []
        if instance.dosage:
            details.append(
                _("Dosage")
                + ": "
                + str(instance.dosage)
                + " "
                + instance.get_dosage_unit_display()
            )
        if instance.notes:
            details.append(instance.notes)
        edit_link = reverse("core:medication-update", args=[instance.id])

        if min_date <= instance.time <= max_date:
            events.append(
                {
                    "time": timezone.localtime(instance.time),
                    "event": _("%(child)s took %(medication)s.")
                    % {
                        "child": instance.child.first_name,
                        "medication": instance.name,
                    },
                    "details": details,
                    "edit_link": edit_link,
                    "model_name": instance.model_name,
                    "type": "start" if instance.next_dose_time else None,
                    "tags": instance.tags.all(),
                }
            )
        if instance.next_dose_time and min_date <= instance.next_dose_time <= max_date:
            events.append(
                {
                    "time": timezone.localtime(instance.next_dose_time),
                    "event": _("%(child)s's %(medication)s dose wore off.")
                    % {
                        "child": instance.child.first_name,
                        "medication": instance.name,
                    },
                    "details": [],
                    "edit_link": edit_link,
                    "model_name": instance.model_name,
                    "type": "end",
                    "tags": instance.tags.all(),
                }
            )


def _add_baths(min_date, next_day, events, child, user):
    baths = (
        Bath.objects.filter(time__gte=min_date, time__lt=next_day)
        .select_related("child")
        .prefetch_related("tags")
    )
    if child:
        baths = baths.filter(child=child)
    can_edit = user is None or user.has_perm("core.change_bath")
    for bath in baths:
        events.append(
            {
                "time": timezone.localtime(bath.time),
                "event": _("%(child)s had a bath.") % {"child": bath.child.first_name},
                "details": [bath.notes] if bath.notes else [],
                "edit_link": (
                    reverse("core:bath-update", args=[bath.pk]) if can_edit else None
                ),
                "model_name": bath.model_name,
                "tags": bath.tags.all(),
            }
        )


def _add_notes(min_date, max_date, events, child):
    instances = Note.objects.filter(time__range=(min_date, max_date)).order_by("-time")
    if child:
        instances = instances.filter(child=child)
    for instance in instances:
        events.append(
            {
                "time": timezone.localtime(instance.time),
                "details": [instance.note],
                "edit_link": reverse("core:note-update", args=[instance.id]),
                "model_name": instance.model_name,
                "tags": instance.tags.all(),
            }
        )


def _add_temperature_measurements(min_date, max_date, events, child):
    instances = Temperature.objects.filter(time__range=(min_date, max_date)).order_by(
        "-time"
    )
    if child:
        instances = instances.filter(child=child)
    for instance in instances:
        details = []
        if instance.notes:
            details.append(instance.notes)
        if instance.temperature:
            details.append(_("Temperature") + ": " + str(instance.temperature))
        events.append(
            {
                "time": timezone.localtime(instance.time),
                "event": _("%(child)s had a temperature measurement.")
                % {
                    "child": instance.child.first_name,
                },
                "details": details,
                "edit_link": reverse("core:temperature-update", args=[instance.id]),
                "model_name": instance.model_name,
                "tags": instance.tags.all(),
            }
        )
