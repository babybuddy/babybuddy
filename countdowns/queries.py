"""Read projections with explicit permissions and bounded pagination."""

from django.utils import timezone
from .services import authorize
from .models import CountdownActivity, CountdownPreset


def preset_data(preset):
    return {
        "id": preset.pk,
        "reason": preset.reason,
        "minutes": preset.duration_seconds // 60,
        "active": preset.active,
        "version": preset.version,
    }


def activity_data(activity):
    return {
        "id": activity.pk,
        "preset_id": activity.preset_id,
        "child_id": activity.child_id,
        "child": str(activity.child),
        "reason": activity.reason,
        "duration_seconds": activity.duration_seconds,
        "started_at": activity.started_at.isoformat(),
        "due_at": activity.due_at.isoformat(),
        "ended_at": activity.ended_at.isoformat() if activity.ended_at else None,
        "status": activity.status,
        "notes": activity.notes,
        "version": activity.version,
        "owner": activity.created_by.get_username() if activity.created_by else "",
        "elapsed_seconds": (
            int((activity.ended_at - activity.started_at).total_seconds())
            if activity.ended_at
            else 0
        ),
    }


def listing(user, child_id=None, status="running", page=1, since=None, until=None):
    authorize(user, "view_countdownactivity")
    query = CountdownActivity.objects.select_related("child", "created_by")
    if child_id is not None:
        query = query.filter(child_id=child_id)
    if status == "history":
        query = query.exclude(status="running")
    elif status != "all":
        query = query.filter(status=status)
    if since:
        query = query.filter(started_at__gte=since)
    if until:
        query = query.filter(started_at__lt=until)
    total = query.count()
    return {
        "server_now": timezone.now().isoformat(),
        "items": [
            activity_data(a)
            for a in query.order_by("-started_at", "-pk")[(page - 1) * 20 : page * 20]
        ],
        "total": total,
        "presets": (
            [preset_data(p) for p in CountdownPreset.objects.order_by("reason", "pk")]
            if user.has_perm("countdowns.view_countdownpreset")
            else []
        ),
        "can_start": user.has_perm("countdowns.add_countdownactivity")
        and user.has_perm("countdowns.view_countdownpreset"),
        "can_change": user.has_perm("countdowns.change_countdownactivity"),
        "can_create_preset": user.has_perm("countdowns.add_countdownpreset"),
        "can_edit_preset": user.has_perm("countdowns.change_countdownpreset"),
    }
