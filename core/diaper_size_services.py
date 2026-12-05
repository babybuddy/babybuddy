"""Permission-aware measurement adapter for diaper size planning."""

from django.utils import timezone
from core.models import Weight
from core.diaper_size_forecast import forecast
from reports.measurements import normalized


def size_forecast(user, child_id, size, now):
    today = timezone.localdate(now)
    if not user.has_perm("core.view_weight"):
        return forecast([], size, today) | {"status": "permission_denied"}
    records = Weight.objects.filter(child_id=child_id, date__lte=today).order_by(
        "date", "pk"
    )
    points = []
    for record in records:
        value = normalized(record.weight, record.unit, weight=True)
        if value is not None:
            points.append((record.date.isoformat(), value))
    return forecast(points, size, today)
