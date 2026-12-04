"""Typed, session-authenticated feeding summaries for overview and reports."""

from datetime import date
from django.core.exceptions import PermissionDenied
from django.utils.translation import gettext as _
from ninja import Router, Schema, Query
from ninja.errors import HttpError
from core.models import Child
from reports.feeding_summary_queries import feeding_summary

from .care_insights import InsightOutput

router = Router(tags=["Reports"])


class QuantityOutput(Schema):
    value: float
    unit: str


class FoodSummaryOutput(Schema):
    name: str
    uses: int
    days_used: int
    last_day: str
    rating: float | None
    rating_count: int
    volume: QuantityOutput | None
    weight: QuantityOutput | None


class FeedingSummaryOutput(Schema):
    insights: list[InsightOutput] = []
    start: str
    end: str
    count: int
    active_days: int
    breast_count: int
    breast_seconds: float
    volume: QuantityOutput | None
    weight: QuantityOutput | None
    unspecified_count: int
    food_count: int
    foods: list[FoodSummaryOutput]
    leaders: dict[str, list[str]]


@router.get("/feeding-summary/", response=FeedingSummaryOutput)
def summary(
    request,
    child_id: int,
    days: int = 30,
    end_date: date | None = Query(None, gt=date(1900, 1, 1), lt=date.max),
):
    if days not in (1, 7, 30, 90):
        raise HttpError(422, _("Unsupported period."))
    try:
        return feeding_summary(request.user, child_id, days, end_date)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    except Child.DoesNotExist:
        raise HttpError(404, _("Page not found."))
