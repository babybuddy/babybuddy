"""Permission-aware measurement adapter for diaper size planning."""

from django.utils import timezone
from core.models import Child, Weight
from core.diaper_brand_limits import custom_reference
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
    child = Child.objects.get(pk=child_id)
    reference = custom_reference(size, child.diaper_brand, child.diaper_size_limits)
    return forecast(points, size, today, reference=reference)
