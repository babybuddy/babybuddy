"""Read a bounded upcoming agenda without inventing legacy prescriptions."""

from datetime import timedelta
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone, formats
from django.utils.translation import gettext as _
from dashboard.workspace.catalog import require_active
from .models import CalendarEvent, MedicationTreatment
from .forms import treatment_schedule
from core.medications.domain.schedule import occurrences


def upcoming(user, child_id=None, now=None):
    require_active(user)
    if not user.has_perm("core.view_child"):
        raise PermissionDenied
    now = now or timezone.now()
    end = now + timedelta(days=3)
    filters = {"child_id": child_id} if child_id else {}
    events, doses = [], []
    if user.has_perm("careplans.view_calendarevent"):
        for event in (
            CalendarEvent.objects.filter(
                cancelled=False, start__gte=now, start__lt=end, **filters
            )
            .select_related("child")
            .order_by("start", "pk")
        ):
            events.append(
                {
                    "id": str(event.pk),
                    "title": event.title,
                    "child": str(event.child),
                    "at": event.start.isoformat(),
                    "detail": event.location,
                    "href": f"#/entries/events/{event.pk}",
                }
            )
    if user.has_perm("careplans.view_medicationtreatment") and user.has_perm(
        "core.view_medication"
    ):
        for treatment in MedicationTreatment.objects.filter(
            cancelled=False, start__lt=end, **filters
        ).select_related("child"):
            values = {
                key: getattr(treatment, key)
                for key in (
                    "start",
                    "end",
                    "time_zone",
                    "interval_minutes",
                    "daily_times",
                )
            }
            try:
                scheduled = occurrences(treatment_schedule(values), now, end)
            except ValueError as error:
                raise ValidationError(
                    _("Review the treatment schedule and time zone.")
                ) from error
            amount = formats.number_format(
                format(treatment.dosage, ".4f").rstrip("0").rstrip(".")
            )
            for at in scheduled:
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
                                    f"{amount} {treatment.get_dosage_unit_display()}",
                                    treatment.instructions,
                                ),
                            )
                        ),
                        "href": f"#/entries/treatments/{treatment.pk}",
                    }
                )
    doses.sort(key=lambda item: (item["at"], item["id"]))
    return {
        "server_now": now.isoformat(),
        "until": end.isoformat(),
        "events": events,
        "doses": doses,
    }
