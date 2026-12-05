"""Treatment activation and explicitly recorded, unscheduled administrations."""

from datetime import datetime
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone, formats
from django.utils.translation import gettext as _
from core.models import Medication
from core.medications.domain.schedule import local_instant
from dashboard.workspace.catalog import require_active
from .models import MedicationTreatment, DoseAdministration
from .administrations import signature, result, DoseConflict


def authorize(user, permission=None):
    require_active(user)
    permissions = ["core.view_child", "careplans.view_medicationtreatment"]
    if permission:
        permissions.append(permission)
    if not all(user.has_perm(name) for name in permissions):
        raise PermissionDenied


def describe(user, treatment):
    return {
        "id": treatment.pk,
        "child_id": treatment.child_id,
        "name": treatment.name,
        "detail": " · ".join(
            filter(
                None,
                [
                    f"{formats.number_format(treatment.dosage)} {treatment.get_dosage_unit_display()}",
                    treatment.instructions,
                ],
            )
        ),
        "mode": treatment.schedule_mode,
        "active": not treatment.cancelled,
        "start": treatment.start.isoformat(),
        "end": treatment.end.isoformat() if treatment.end else None,
        "interval_minutes": treatment.interval_minutes,
        "daily_times": treatment.daily_times,
        "signature": signature(treatment),
        "can_change": user.has_perm("careplans.change_medicationtreatment"),
        "can_record": user.has_perm("core.add_medication")
        and user.has_perm("core.view_medication")
        and not treatment.cancelled
        and treatment.schedule_mode == "manual",
    }


def treatments(user, child_id=None):
    authorize(user)
    query = MedicationTreatment.objects.all()
    if child_id:
        query = query.filter(child_id=child_id)
    return {
        "can_add": user.has_perm("careplans.add_medicationtreatment"),
        "items": [
            describe(user, row) for row in query.order_by("cancelled", "name", "pk")
        ],
    }


@transaction.atomic
def activate(user, treatment_id, active, expected_signature):
    authorize(user, "careplans.change_medicationtreatment")
    treatment = MedicationTreatment.objects.select_for_update().get(pk=treatment_id)
    if treatment.cancelled == (not active):
        return describe(user, treatment)
    if signature(treatment) != expected_signature:
        raise DoseConflict(_("The treatment changed. Refresh the list."))
    now = timezone.now()
    if active and treatment.end is not None and treatment.end <= now:
        raise ValidationError(
            _("Update the end date before activating this treatment.")
        )
    treatment.cancelled = not active
    if active:
        treatment.alerts_started_at = now
    treatment.save(update_fields=["cancelled", "alerts_started_at"])
    return describe(user, treatment)


@transaction.atomic
def record(
    user, treatment_id, expected_signature, request_key, time_mode, taken_at=None
):
    authorize(user, "core.add_medication")
    if not user.has_perm("core.view_medication"):
        raise PermissionDenied
    treatment = MedicationTreatment.objects.select_for_update().get(pk=treatment_id)
    try:
        explicit = datetime.fromisoformat(taken_at) if taken_at else None
        if explicit is not None and timezone.is_naive(explicit):
            explicit = local_instant(explicit, timezone.get_current_timezone())
        if time_mode not in ("now", "explicit") or (time_mode == "explicit") != (
            explicit is not None
        ):
            raise ValueError
    except ValueError as error:
        raise ValidationError(_("Enter a valid administration time.")) from error
    previous = (
        DoseAdministration.objects.filter(request_key=request_key)
        .select_related("medication")
        .first()
    )
    if previous:
        if (
            previous.treatment_id != treatment.pk
            or previous.recorded_by_id != user.pk
            or not previous.unscheduled
            or previous.time_mode != time_mode
            or (explicit is not None and previous.medication.time != explicit)
        ):
            raise DoseConflict(_("This confirmation belongs to another dose."))
        return result(previous)
    now = timezone.now()
    actual = explicit or now
    if (
        treatment.schedule_mode != "manual"
        or treatment.cancelled
        or signature(treatment) != expected_signature
    ):
        raise DoseConflict(_("The treatment changed. Refresh the list."))
    if actual > now or (treatment.end is not None and actual >= treatment.end):
        raise ValidationError(_("Enter a valid administration time."))
    medication = Medication.objects.create(
        child_id=treatment.child_id,
        name=treatment.name,
        dosage=treatment.dosage,
        dosage_unit=treatment.dosage_unit,
        notes=treatment.instructions,
        time=actual,
    )
    outcome = DoseAdministration.objects.create(
        treatment=treatment,
        scheduled_at=actual,
        unscheduled=True,
        medication=medication,
        recorded_by=user,
        request_key=request_key,
        time_mode=time_mode,
        status="given",
    )
    return result(outcome)
