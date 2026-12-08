"""Complete, permission-aware daily summaries for additional care records."""

from datetime import datetime, time, timedelta, timezone as dt_timezone
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from babybuddy.models import access_expired
from core.models import Child, Incident
from custom_activities.models import ActivityEntry


def overlap_seconds(start, end, lower, upper):
    """Measure the intersection in elapsed seconds, including DST transitions."""
    start, end, lower, upper = (
        value.astimezone(dt_timezone.utc) for value in (start, end, lower, upper)
    )
    return max(0, (min(end, upper) - max(start, lower)).total_seconds())


def activity_summary(user, day, child_id=None):
    if (
        not user.is_active
        or access_expired(user)
        or not user.has_perm("core.view_child")
    ):
        raise PermissionDenied
    scope = {}
    if child_id is not None:
        scope["child"] = Child.objects.get(pk=child_id)
    lower = timezone.make_aware(datetime.combine(day, time.min))
    upper = timezone.make_aware(datetime.combine(day + timedelta(days=1), time.min))
    result = {"incidents": None, "activities": None}
    if user.has_perm("core.view_incident"):
        rows = Incident.objects.filter(**scope, time__gte=lower, time__lt=upper)
        latest = rows.select_related("situation").order_by("-time", "-pk").first()
        result["incidents"] = {
            "count": rows.count(),
            "latest_at": latest.time.isoformat() if latest else None,
            "latest_name": str(latest.situation) if latest else "",
        }
    if user.has_perm("custom_activities.view_activityentry"):
        rows = ActivityEntry.objects.filter(**scope)
        completed = rows.filter(ended_at__isnull=False)
        durations = completed.filter(
            started_at__lt=upper, ended_at__gt=lower
        ).values_list("started_at", "ended_at")
        result["activities"] = {
            "completed": completed.filter(
                started_at__gte=lower, started_at__lt=upper
            ).count(),
            "running": rows.filter(ended_at__isnull=True).count(),
            "duration_seconds": sum(
                overlap_seconds(start, end, lower, upper) for start, end in durations
            ),
        }
    return result
