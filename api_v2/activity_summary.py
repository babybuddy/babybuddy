"""Read-only daily activity summary with explicit session authorization."""

from datetime import date
from django.core.exceptions import PermissionDenied
from django.utils.translation import gettext as _
from ninja import Router, Schema, Query
from ninja.errors import HttpError
from core.models import Child
from dashboard.activity_summary import activity_summary

router = Router(tags=["Dashboard"])


class IncidentSummary(Schema):
    count: int
    latest_at: str | None
    latest_name: str


class CustomActivitySummary(Schema):
    completed: int
    running: int
    duration_seconds: float


class ActivitySummaryOutput(Schema):
    incidents: IncidentSummary | None
    activities: CustomActivitySummary | None


@router.get("/overview/activity-summary/", response=ActivitySummaryOutput)
def summary(request, day: date = Query(..., lt=date.max), child_id: int | None = None):
    try:
        return activity_summary(request.user, day, child_id)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    except Child.DoesNotExist:
        raise HttpError(404, _("Page not found."))
