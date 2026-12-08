"""Permission-checked BMI estimates reuse the five-day measurement window."""

from core.models import Child, Weight, Height
from datetime import date, timedelta
from reports.measurements import BMI_WINDOW_DAYS, calculated_bmi
from django.core.exceptions import PermissionDenied
from babybuddy.models import access_expired


def estimates(user, child_id, start=None, end=None):
    if (
        not user.is_active
        or access_expired(user)
        or not user.has_perms(
            ["core.view_child", "core.view_weight", "core.view_height"]
        )
    ):
        raise PermissionDenied
    child = Child.objects.get(pk=child_id)
    filters = {"child": child}
    if start is not None:
        filters["date__gte"] = start - timedelta(days=BMI_WINDOW_DAYS)
    if end is not None:
        filters["date__lte"] = end + timedelta(days=BMI_WINDOW_DAYS)
    return [
        {"at": at, "value": value}
        for at, value in calculated_bmi(
            Weight.objects.filter(**filters), Height.objects.filter(**filters)
        )
        if (start is None or date.fromisoformat(at[:10]) >= start)
        and (end is None or date.fromisoformat(at[:10]) <= end)
    ]
