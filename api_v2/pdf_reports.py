"""Session-authenticated private PDF requests and downloads."""

from datetime import date
from typing import Literal
from uuid import UUID
from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, JsonResponse
from django.utils import timezone
from django.utils.translation import gettext as _
from ninja import Router, Schema
from pydantic import Field
from ninja.errors import HttpError
from ninja.security import django_auth
from core.models import Child
from reports.models import PDFReport
from reports.bmi_estimates import estimates
from reports.pdf import service
from reports.pdf.languages import choices
from reports.pdf.options import MAX_DAYS, PERIODS

router = Router(tags=["PDF reports"], auth=django_auth)


class ReportInput(Schema):
    child_id: int
    days: int = Field(ge=1, le=MAX_DAYS, strict=True)
    end_date: date
    language: str | None = None
    theme: Literal["current", "blue", "pink"] = "current"


class ReportOutput(Schema):
    id: UUID
    days: int
    end_date: date
    status: str
    created_at: str
    theme: Literal["current", "blue", "pink"] = "current"


class LanguageOutput(Schema):
    code: str
    label: str


class ReportList(Schema):
    languages: list[LanguageOutput]
    enabled: bool
    today: date
    reports: list[ReportOutput]
    themes: list[LanguageOutput]
    periods: list[int]
    max_days: int


def output(report):
    return dict(
        id=report.id,
        days=report.days,
        end_date=report.end_date,
        status=report.status,
        created_at=report.created_at.isoformat(),
        theme=report.theme,
    )


def invoke(function, *args):
    try:
        return function(*args)
    except PermissionDenied:
        raise HttpError(403, _("Permission denied."))
    except (Child.DoesNotExist, PDFReport.DoesNotExist, FileNotFoundError):
        raise HttpError(404, _("Page not found."))
    except ValidationError as error:
        return JsonResponse({"errors": {"__all__": [_(error.messages[0])]}}, status=400)


@router.get("/pdf-reports/", response=ReportList)
def listing(request, child_id: int):
    reports = invoke(service.list_reports, request.user, child_id)
    return dict(
        enabled=settings.CELERY_ENABLED,
        languages=choices(),
        today=timezone.localdate(),
        reports=[output(r) for r in reports],
        themes=[
            {"code": "current", "label": _("Current theme")},
            {"code": "blue", "label": _("Blue keepsake")},
            {"code": "pink", "label": _("Pink keepsake")},
        ],
        periods=list(PERIODS),
        max_days=MAX_DAYS,
    )


@router.post("/pdf-reports/", response=ReportOutput)
def create(request, payload: ReportInput):
    result = invoke(
        service.create_report,
        request.user,
        payload.child_id,
        payload.days,
        payload.end_date,
        payload.language,
        payload.theme,
    )
    return result if isinstance(result, JsonResponse) else output(result)


@router.get("/pdf-reports/{report_id}/download/")
def download(request, report_id: UUID):
    stream = invoke(service.download_report, request.user, report_id)
    if isinstance(stream, JsonResponse):
        return stream
    response = FileResponse(
        stream,
        as_attachment=True,
        filename=f"care-report-{report_id}.pdf",
        content_type="application/pdf",
    )
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


class BMIEstimate(Schema):
    at: str
    value: float


@router.get("/measurements/bmi-estimates/", response=list[BMIEstimate])
def bmi_estimates(request, child_id: int):
    return invoke(estimates, request.user, child_id)


class GrowthChart(Schema):
    data: list[dict]
    layout: dict
    reference_missing: bool
    reference_sex: str
    corrected_age: bool
    unconverted: list[dict] = []


@router.get("/measurements/growth/{kind}/", response=GrowthChart)
def growth_chart(
    request,
    child_id: int,
    kind: Literal["weight", "height", "head-circumference", "bmi"],
):
    from reports.growth import chart

    return invoke(chart, request.user, child_id, kind)
