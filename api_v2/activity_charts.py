"""Read-only period contracts for the activity chart components."""

from datetime import date

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils.translation import gettext as _
from ninja import Router, Schema
from ninja.errors import HttpError

from core.models import Child
from dashboard.activity_charts import chart_data

router = Router(tags=["Activity charts"])


class ActivityOutput(Schema):
    id: str
    kind: str
    label: str
    start_at: str | None
    end_at: str | None
    date: str | None
    ongoing: bool
    point: bool
    notes: str


class ChartCategoryOutput(Schema):
    kind: str
    label: str
    color: str


class ChartsOutput(Schema):
    activities: list[ActivityOutput]
    categories: list[ChartCategoryOutput]
    time_zone: str
    server_now: str


@router.get("/activity-charts/", response=ChartsOutput)
def charts(request, child_id: int, start_date: date, end_date: date):
    try:
        return chart_data(request.user, child_id, start_date, end_date)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    except Child.DoesNotExist:
        raise HttpError(404, _("Child not found."))
    except ValidationError:
        raise HttpError(422, _("Choose a period of at most 31 days."))
