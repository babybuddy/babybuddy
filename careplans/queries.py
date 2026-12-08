"""Read a bounded upcoming agenda without inventing legacy prescriptions."""

from datetime import timedelta, datetime, date, time
from django.db.models import Q
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone, formats
from django.utils.translation import gettext as _
from dashboard.workspace.catalog import require_active
from .models import CalendarEvent, MedicationTreatment, DoseAdministration
from .administrations import signature, schedule_values
from .forms import treatment_schedule
from core.medications.domain.schedule import occurrences


def upcoming(
    user,
    child_id=None,
    now=None,
    *,
    begin=None,
    end=None,
    overlapping=False,
    dose_days=1,
):
    require_active(user)
    if not user.has_perm("core.view_child"):
        raise PermissionDenied
    now = now or timezone.now()
    calendar_window = begin is not None
    begin = begin or now
    end = end or now + timedelta(days=3)
    today = timezone.localdate(now)
    dose_begin = (
        begin
        if calendar_window
        else timezone.make_aware(datetime.combine(today, time.min))
    )
    dose_end = (
        end
        if calendar_window
        else timezone.make_aware(
            datetime.combine(today + timedelta(days=dose_days), time.min)
        )
    )
    filters = {"child_id": child_id} if child_id else {}
    events, doses = [], []
    if user.has_perm("careplans.view_calendarevent"):
        event_query = (
            CalendarEvent.objects.filter(
                cancelled=False, start__lt=end, **filters
            ).filter(Q(end__gt=begin) | Q(end__isnull=True, start__gte=begin))
            if overlapping
            else CalendarEvent.objects.filter(
                cancelled=False, start__gte=begin, start__lt=end, **filters
            )
        )
        for event in event_query.select_related("child").order_by("start", "pk"):
            events.append(
                {
                    "id": str(event.pk),
                    "title": event.title,
                    "child": str(event.child),
                    "at": event.start.isoformat(),
                    "end": event.end.isoformat() if event.end else None,
                    "detail": event.location,
                    "href": f"#/entries/events/{event.pk}",
                }
            )
    if user.has_perm("careplans.view_medicationtreatment") and user.has_perm(
        "core.view_medication"
    ):
        confirmed = {
            (entry.treatment_id, entry.scheduled_at): entry
            for entry in DoseAdministration.objects.filter(
                scheduled_at__gte=dose_begin,
                scheduled_at__lt=dose_end,
                **({"treatment__child_id": child_id} if child_id else {}),
            ).select_related("medication", "medication__child", "treatment__child")
        }
        for treatment in MedicationTreatment.objects.filter(
            cancelled=False, start__lt=dose_end, **filters
        ).select_related("child"):
            if treatment.schedule_mode == "manual":
                continue
            values = schedule_values(treatment)
            try:
                scheduled = occurrences(
                    treatment_schedule(values), dose_begin, dose_end
                )
            except ValueError as error:
                raise ValidationError(
                    _("Review the treatment schedule and time zone.")
                ) from error
            amount = formats.number_format(
                format(treatment.dosage, ".4f").rstrip("0").rstrip(".")
            )
            version = signature(treatment)
            for at in scheduled:
                outcome = confirmed.get((treatment.pk, at))
                if outcome:
                    continue
                if (
                    treatment.schedule_mode == "when_needed"
                    and at + timedelta(minutes=treatment.interval_minutes) <= now
                ):
                    continue
                doses.append(
                    {
                        "id": f"{treatment.pk}:{at.isoformat()}",
                        "title": treatment.name,
                        "child": str(treatment.child),
                        "at": at.isoformat(),
                        "detail": " · ".join(
                            filter(
                                None,
                                (
                                    (
                                        _("As-needed reminder")
                                        if treatment.schedule_mode == "when_needed"
                                        else ""
                                    ),
                                    f"{amount} {treatment.get_dosage_unit_display()}",
                                    treatment.instructions,
                                ),
                            )
                        ),
                        "href": f"#/calendar?date={timezone.localdate(at).isoformat()}",
                        "treatment_id": treatment.pk,
                        "signature": version,
                        "taken_at": None,
                        "medication_id": None,
                        "can_confirm": user.has_perm("core.add_medication"),
                        "can_skip": user.has_perm("core.add_medication"),
                        "status": "pending",
                        "as_needed": treatment.schedule_mode == "when_needed",
                        "is_future": at > now,
                    }
                )
        for outcome in confirmed.values():
            medication = outcome.medication
            skipped = outcome.status == "skipped"
            record = outcome.treatment if skipped else medication
            doses.append(
                {
                    "id": f"{outcome.treatment_id}:{outcome.scheduled_at.isoformat()}",
                    "title": record.name,
                    "child": str(record.child),
                    "at": outcome.scheduled_at.isoformat(),
                    "taken_at": None if skipped else medication.time.isoformat(),
                    "medication_id": None if skipped else medication.pk,
                    "treatment_id": outcome.treatment_id,
                    "signature": "",
                    "status": outcome.status,
                    "as_needed": outcome.treatment.schedule_mode == "when_needed",
                    "unscheduled": outcome.unscheduled,
                    "skipped_at": outcome.recorded_at.isoformat() if skipped else None,
                    "can_confirm": False,
                    "detail": " · ".join(
                        filter(
                            None,
                            (
                                f"{formats.number_format(record.dosage)} {record.get_dosage_unit_display()}",
                                record.instructions if skipped else medication.notes,
                            ),
                        )
                    ),
                    "href": (
                        f"#/calendar?date={timezone.localdate(outcome.scheduled_at).isoformat()}"
                        if skipped
                        else f"#/entries/medication/{medication.pk}"
                    ),
                }
            )
    doses.sort(key=lambda item: (item["at"], item["id"]))
    return {
        "server_now": now.isoformat(),
        "until": end.isoformat(),
        "events": events,
        "doses": doses,
    }


def calendar_month(user, year, month, child_id=None, now=None):
    require_active(user)
    if not user.has_perm("core.view_child"):
        raise PermissionDenied
    try:
        first = date(year, month, 1)
        begin_day = first - timedelta(days=first.weekday())
        days = [begin_day + timedelta(days=offset) for offset in range(42)]
        begin = timezone.make_aware(datetime.combine(begin_day, time.min))
        end = timezone.make_aware(
            datetime.combine(begin_day + timedelta(days=42), time.min)
        )
    except (ValueError, OverflowError) as error:
        raise ValidationError(_("Choose a valid calendar month.")) from error
    agenda = upcoming(user, child_id, now, begin=begin, end=end, overlapping=True)
    result = []
    for day in days:
        start = timezone.make_aware(datetime.combine(day, time.min))
        finish = timezone.make_aware(
            datetime.combine(day + timedelta(days=1), time.min)
        )
        events = [
            item
            for item in agenda["events"]
            if datetime.fromisoformat(item["at"]) < finish
            and (
                datetime.fromisoformat(item["end"]) > start
                if item["end"]
                else datetime.fromisoformat(item["at"]) >= start
            )
        ]
        doses = [
            item
            for item in agenda["doses"]
            if start <= datetime.fromisoformat(item["at"]) < finish
        ]
        result.append(
            {
                "date": day.isoformat(),
                "in_month": day.month == month,
                "events": events,
                "doses": doses,
            }
        )
    return {"server_now": agenda["server_now"], "days": result}
