"""Atomic confirmation shared by the calendar and other care surfaces."""

from decimal import Decimal
import hashlib
import json
from datetime import datetime, timedelta
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from core.models import Medication
from core.medications.domain.schedule import occurrences, instant, local_instant
from core.medications.domain.treatment_mode import alert_origin
from dashboard.workspace.catalog import require_active
from .forms import treatment_schedule
from .models import MedicationTreatment, DoseAdministration


class DoseConflict(Exception):
    """The displayed schedule or confirmation changed."""


def schedule_values(treatment):
    return {
        name: getattr(treatment, name)
        for name in ("start", "end", "time_zone", "interval_minutes", "daily_times")
    } | {"start": alert_origin(treatment.start, treatment.alerts_started_at)}


def signature(treatment):
    values = {
        **schedule_values(treatment),
        **{
            name: getattr(treatment, name)
            for name in (
                "child_id",
                "name",
                "dosage",
                "dosage_unit",
                "instructions",
                "cancelled",
            )
        },
    }
    values["dosage"] = format(Decimal(treatment.dosage), ".4f")
    if treatment.schedule_mode != "scheduled":
        values["schedule_mode"] = treatment.schedule_mode
    return hashlib.sha256(
        json.dumps(values, sort_keys=True, default=str).encode()
    ).hexdigest()


def result(outcome):
    return {
        "medication_id": outcome.medication_id,
        "taken_at": (
            outcome.medication.time.isoformat() if outcome.medication_id else None
        ),
        "status": outcome.status,
        "recorded_at": outcome.recorded_at.isoformat(),
    }


@transaction.atomic
def confirm_dose(
    user,
    treatment_id,
    scheduled_at,
    expected_signature,
    request_key,
    time_mode,
    taken_at=None,
    confirm_early=False,
    *,
    status="given",
):
    require_active(user)
    if status not in ("given", "skipped"):
        raise ValidationError(_("Choose a valid dose status."))
    if not all(
        user.has_perm(name)
        for name in (
            "core.view_child",
            "careplans.view_medicationtreatment",
            "core.view_medication",
            "core.add_medication",
        )
    ):
        raise PermissionDenied
    treatment = MedicationTreatment.objects.select_for_update().get(pk=treatment_id)
    try:
        scheduled_at = instant(scheduled_at)
        explicit = datetime.fromisoformat(taken_at) if taken_at else None
        if explicit is not None and timezone.is_naive(explicit):
            explicit = local_instant(explicit, timezone.get_current_timezone())
        if status == "skipped" and (time_mode != "now" or taken_at is not None):
            raise ValueError
        if time_mode not in ("now", "explicit") or (time_mode == "explicit") != (
            explicit is not None
        ):
            raise ValueError
    except ValueError as error:
        raise ValidationError(_("Enter a valid administration time.")) from error
    existing = (
        DoseAdministration.objects.filter(
            treatment=treatment, scheduled_at=scheduled_at
        )
        .select_related("medication")
        .first()
    )
    if existing:
        if (
            existing.status != status
            or existing.request_key != request_key
            or existing.recorded_by_id != user.pk
            or existing.time_mode != time_mode
            or (explicit is not None and explicit != existing.medication.time)
        ):
            raise DoseConflict(
                _("This dose was already recorded. Refresh the calendar.")
            )
        return result(existing)
    if DoseAdministration.objects.filter(request_key=request_key).exists():
        raise DoseConflict(_("This confirmation belongs to another dose."))
    if treatment.cancelled or signature(treatment) != expected_signature:
        raise DoseConflict(_("The treatment changed. Refresh the calendar."))
    if treatment.schedule_mode == "manual":
        raise ValidationError(_("This treatment has no scheduled doses."))
    now = timezone.now()
    actual = explicit if explicit is not None else now
    if status == "given" and (
        actual > now or (scheduled_at > now and not confirm_early)
    ):
        raise ValidationError(
            _("Check the actual time and explicitly confirm an early administration.")
        )
    try:
        if scheduled_at not in occurrences(
            treatment_schedule(schedule_values(treatment)),
            scheduled_at,
            scheduled_at + timedelta(minutes=1),
        ):
            raise ValueError
    except ValueError as error:
        raise ValidationError(
            _("This time is not part of the treatment schedule.")
        ) from error
    medication = (
        Medication.objects.create(
            child_id=treatment.child_id,
            name=treatment.name,
            dosage=treatment.dosage,
            dosage_unit=treatment.dosage_unit,
            notes=treatment.instructions,
            time=actual,
        )
        if status == "given"
        else None
    )
    outcome = DoseAdministration.objects.create(
        treatment=treatment,
        scheduled_at=scheduled_at,
        medication=medication,
        recorded_by=user,
        request_key=request_key,
        time_mode=time_mode,
        status=status,
    )
    return result(outcome)
