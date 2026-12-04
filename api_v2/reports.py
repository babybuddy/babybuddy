"""Session-authenticated, read-only report endpoints."""

from typing import Any, Literal
from django.core.exceptions import PermissionDenied
from django.utils.translation import gettext as _
from ninja import Router, Schema
from ninja.errors import HttpError
from core.models import Child
from reports.services import report_catalog, report_data
from .feeding_summary import FeedingSummaryOutput
from .care_insights import InsightOutput

router = Router(tags=["Reports"])


class ReportOutput(Schema):
    id: str
    label: str


class MedicationRecordOutput(Schema):
    id: int
    at: str
    dosage: str
    unit: str
    scheduled_at: str | None
    interval_seconds: float | None
    previous_at: str | None


class MedicationGroupOutput(Schema):
    id: str
    name: str
    treatment_id: int | None
    records: list[MedicationRecordOutput]


class PatternBlockOutput(Schema):
    label: str
    href: str
    id: int
    day: str
    start: str
    end: str
    start_minute: float
    end_minute: float
    duration_seconds: float


class MilestoneAchievementOutput(Schema):
    code: str
    text: str
    source: str
    day: str
    expected_on: str
    detail: str


class FigureOutput(Schema):
    insights: list[InsightOutput] = []
    feeding_summary: FeedingSummaryOutput | None = None
    milestones: list[MilestoneAchievementOutput] = []
    blocks: list[PatternBlockOutput] = []
    medications: list[MedicationGroupOutput] = []
    treatment_access: bool = False
    data: list[dict[str, Any]]
    layout: dict[str, Any]
    reference_sex: str = ""
    reference_missing: bool = False
    unconverted: list[dict[str, Any]] = []


@router.get("/reports/", response=list[ReportOutput])
def catalog(request):
    try:
        return report_catalog(request.user)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))


@router.get("/reports/{report_id}/", response=FigureOutput)
def detail(
    request,
    report_id: str,
    child_id: int,
    reference: Literal["auto", "off", "boy", "girl"] = "auto",
    grouping: Literal["type", "occurrence"] = "type",
):
    try:
        return report_data(request.user, child_id, report_id, reference, grouping)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    except (Child.DoesNotExist, KeyError):
        raise HttpError(404, _("Page not found."))
