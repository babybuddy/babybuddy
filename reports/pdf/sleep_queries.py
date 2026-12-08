"""Read the independent, explicitly labeled ninety-day sleep window."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from django.utils import timezone
from core.models import Sleep
from reports.sleep_pattern import sleep_pattern


def append_sleep_window(user, child, snapshot, permissions, zone):
    permission = "core.view_sleep"
    if not user.has_perm(permission):
        return
    tz = ZoneInfo(zone)
    end = date.fromisoformat(snapshot["end"])
    start = end - timedelta(days=89)
    lower = datetime.combine(start, time.min, tz)
    upper = min(datetime.combine(end + timedelta(days=1), time.min, tz), timezone.now())
    rows = list(
        Sleep.objects.filter(child=child, start__gte=lower, start__lt=upper).values(
            "start", "end", "nap"
        )
    )
    snapshot["sleep_pattern"] = dict(
        start=start.isoformat(),
        end=end.isoformat(),
        **sleep_pattern(rows, lower, upper, tz),
    )
    if rows and permission not in permissions:
        permissions.append(permission)
