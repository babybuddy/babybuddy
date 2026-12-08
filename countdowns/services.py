"""Permission-aware, transactional countdown use cases."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction, IntegrityError
from django.db.models import F
from django.utils import timezone
from django.utils.translation import gettext as _
from core.models import Child
from dashboard.workspace.catalog import require_active
from .models import CountdownPreset, CountdownActivity
from .domain import preset_values, deadline, terminal_values
from audit.recording import audited_update


class Conflict(Exception):
    """A newer state exists; clients must reload before editing."""


def authorize(user, *permissions):
    require_active(user)
    if not user.has_perm("core.view_child") or not all(
        user.has_perm("countdowns." + p) for p in permissions
    ):
        raise PermissionDenied


def save_preset(user, reason, minutes, active=True, pk=None, version=None):
    authorize(user, "change_countdownpreset" if pk else "add_countdownpreset")
    try:
        reason, seconds = preset_values(reason, minutes)
    except ValueError as error:
        raise ValidationError(
            _("Enter a reason and a duration from 1 to 1440 minutes.")
        ) from error
    if pk is None:
        return CountdownPreset.objects.create(
            reason=reason, duration_seconds=seconds, active=active, created_by=user
        )
    changed = audited_update(
        CountdownPreset.objects.filter(pk=pk, version=version),
        reason=reason,
        duration_seconds=seconds,
        active=active,
        version=F("version") + 1,
    )
    if not changed:
        raise Conflict(_("This item changed. Refresh and try again."))
    return CountdownPreset.objects.get(pk=pk)


@transaction.atomic
def start(user, preset_id, child_id, request_id, started_at=None):
    authorize(user, "view_countdownpreset", "add_countdownactivity")
    existing = CountdownActivity.objects.filter(request_id=request_id).first()
    if existing:
        if (existing.created_by_id, existing.preset_id, existing.child_id) != (
            user.pk,
            preset_id,
            child_id,
        ):
            raise Conflict(_("This request belongs to another countdown."))
        return existing
    child = Child.objects.get(pk=child_id)
    preset = CountdownPreset.objects.select_for_update().get(pk=preset_id)
    if not preset.active:
        raise ValidationError(_("This preset is archived."))
    now = timezone.now()
    if started_at is not None:
        if timezone.is_naive(started_at) or started_at > now:
            raise ValidationError(_("Invalid start time."))
        now = started_at
    try:
        with transaction.atomic():
            return CountdownActivity.objects.create(
                preset=preset,
                child=child,
                created_by=user,
                request_id=request_id,
                reason=preset.reason,
                duration_seconds=preset.duration_seconds,
                started_at=now,
                due_at=deadline(now, preset.duration_seconds),
            )
    except IntegrityError:
        existing = CountdownActivity.objects.get(request_id=request_id)
        if (existing.created_by_id, existing.preset_id, existing.child_id) != (
            user.pk,
            preset_id,
            child_id,
        ):
            raise Conflict(_("This request belongs to another countdown."))
        return existing


@transaction.atomic
def finalize(pk, now, cancel_user=None):
    from notifications.services import enqueue

    activity = CountdownActivity.objects.get(pk=pk)
    if activity.status != "running":
        return activity
    values = terminal_values(
        activity.started_at, activity.due_at, now, cancel_user is not None
    )
    if values is None:
        return activity
    if values["status"] == "cancelled":
        values["cancelled_by"] = cancel_user
        values["notification_status"] = "cancelled"
    changed = audited_update(
        CountdownActivity.objects.filter(pk=pk, status="running"),
        **values,
        version=F("version") + 1,
    )
    activity.refresh_from_db()
    if changed and activity.status == "completed":
        activity.notification_status = enqueue(activity, now)
        activity.save(update_fields=["notification_status"])
    return activity


def cancel(user, pk, cancelled_at=None):
    authorize(user, "change_countdownactivity")
    now = timezone.now()
    if cancelled_at is not None:
        activity = CountdownActivity.objects.get(pk=pk)
        if (
            timezone.is_naive(cancelled_at)
            or cancelled_at > now
            or cancelled_at < activity.started_at
        ):
            raise ValidationError(_("Invalid cancellation time."))
        now = cancelled_at
    activity = finalize(pk, now, user)
    if activity.status == "completed":
        raise Conflict(_("This countdown already ended. Refresh to view its record."))
    return activity


def save_notes(user, pk, notes, version):
    authorize(user, "change_countdownactivity")
    if len(notes) > 10000:
        raise ValidationError(_("Notes must contain at most 10000 characters."))
    changed = audited_update(
        CountdownActivity.objects.filter(pk=pk, version=version).exclude(
            status="running"
        ),
        notes=notes,
        notes_by=user,
        notes_at=timezone.now(),
        version=F("version") + 1,
    )
    if not changed:
        raise Conflict(
            _("This item changed or is still running. Refresh and try again.")
        )
    return CountdownActivity.objects.get(pk=pk)


def finish_due(now=None):
    now = now or timezone.now()
    ids = list(
        CountdownActivity.objects.filter(status="running", due_at__lte=now)
        .order_by("due_at")
        .values_list("pk", flat=True)[:100]
    )
    for pk in ids:
        finalize(pk, now)
    return len(ids)
