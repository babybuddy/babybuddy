"""Permission-checked feeding summaries and profile unit presentation."""

from datetime import datetime, time, timedelta
from django.core.exceptions import PermissionDenied
from django.db.models import Prefetch, Q
from django.utils import timezone
from babybuddy.models import access_expired
from core.models import Child, Feeding
from core.food_models import FeedingFood
from core.feeding_quantities import CANONICAL, LABELS, convert, preferred_unit
from .feeding_summary import BREAST_METHODS, summarize_feedings
from .care_analysis_queries import breast_insight
from .feeding_breakdown import feeding_breakdown


def feeding_summary(user, child_id, days=30, end_date=None, *, include_breakdown=False):
    if (
        not user.is_active
        or access_expired(user)
        or not user.has_perms(("core.view_child", "core.view_feeding"))
    ):
        raise PermissionDenied
    if type(days) is not int or not 1 <= days <= 365:
        raise ValueError("Unsupported period")
    child = Child.objects.get(pk=child_id)
    end_date = end_date or timezone.localdate()
    start_date = end_date - timedelta(days=days - 1)
    lower = timezone.make_aware(datetime.combine(start_date, time.min))
    upper = timezone.make_aware(
        datetime.combine(end_date + timedelta(days=1), time.min)
    )
    rows = (
        Feeding.objects.filter(child=child)
        .filter(
            Q(start__gte=lower, start__lt=upper)
            | Q(start__lt=lower, end__gt=lower, method__in=BREAST_METHODS)
        )
        .prefetch_related(
            Prefetch(
                "food_portions", queryset=FeedingFood.objects.select_related("food")
            )
        )
        .order_by("start", "pk")
    )
    normalized = [
        dict(
            start=row.start,
            end=row.end,
            day=timezone.localtime(row.start).date().isoformat(),
            method=row.method,
            type=row.type,
            amount=row.amount,
            amount_kind=row.amount_kind,
            foods=[
                dict(
                    name=p.food.name,
                    amount=p.amount,
                    amount_kind=p.amount_kind,
                    rating=p.rating,
                )
                for p in row.food_portions.all()
            ],
        )
        for row in rows
    ]
    result = summarize_feedings(normalized, lower, upper)
    breakdown = (
        feeding_breakdown(normalized, lower, upper) if include_breakdown else None
    )
    if breakdown is not None:
        result["breakdown"] = breakdown
    result["insights"] = [breast_insight(child, min(end_date, timezone.localdate()))]
    for item in [
        result,
        *result["foods"],
        *(breakdown["amounts"] if breakdown else []),
    ]:
        for kind in ("volume", "weight"):
            amount = item[kind]
            unit = preferred_unit(user, kind)
            item[kind] = (
                dict(
                    value=convert(amount, kind, CANONICAL[kind], unit),
                    unit=LABELS[unit],
                )
                if amount is not None
                else None
            )
    return dict(start=start_date.isoformat(), end=end_date.isoformat(), **result)
