"""Session-authenticated historical growth and breastfeeding narratives."""

from datetime import date
from django.core.exceptions import PermissionDenied
from django.utils.translation import gettext as _
from ninja import Router, Schema, Query
from ninja.errors import HttpError
from core.models import Child
from reports.care_analysis_queries import care_insights

router = Router(tags=["Reports"])


class InsightMetric(Schema):
    label: str
    value: str
    detail: str = ""


class InsightComparison(Schema):
    title: str
    status: str
    label: str
    lower: str
    upper: str
    position: float | None
    description: str
    source_label: str
    source_url: str


class InsightOutput(Schema):
    kind: str
    title: str
    paragraphs: list[str]
    metrics: list[InsightMetric] = []
    comparison: InsightComparison | None = None
    details_label: str = ""


class CareInsightsOutput(Schema):
    sections: list[InsightOutput]


@router.get("/care-insights/", response=CareInsightsOutput)
def summary(
    request,
    child_id: int,
    end_date: date | None = Query(None, gt=date(1900, 1, 1), lt=date.max),
):
    try:
        return {"sections": care_insights(request.user, child_id, end_date)}
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    except Child.DoesNotExist:
        raise HttpError(404, _("Page not found."))
