"""Application use cases and durable outbox for asynchronous private PDFs."""

from datetime import timedelta
from uuid import uuid4
import logging
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone, translation
from django.utils.translation import gettext as _
from core.models import Child
from reports.models import PDFReport
from .queries import authorize, snapshot
from .domain import period, summarize
from .languages import resolve
from .render import render_pdf
from .storage import write_pdf, open_pdf
from .options import validate_theme
from .story_queries import enrich_story
from .sleep_queries import append_sleep_window


def create_report(user, child_id, days, end, language=None, theme="current"):
    authorize(user)
    if not settings.CELERY_ENABLED:
        raise ValidationError("Report generation is disabled.")
    try:
        period(end, days)
        validate_theme(theme)
    except ValueError as error:
        message = (
            _("Unsupported PDF theme")
            if str(error) == "Unsupported PDF theme"
            else _("Unsupported period")
        )
        raise ValidationError(message) from error
    if end > timezone.localdate():
        raise ValidationError("The end date cannot be in the future.")
    child = Child.objects.get(pk=child_id)
    language = resolve(language)
    zone = timezone.get_current_timezone_name()
    with translation.override(language):
        data, permissions = snapshot(user, child, days, end, zone)
        append_sleep_window(user, child, data, permissions, zone)
        if theme != "current":
            enrich_story(user, child, data, permissions, zone)
    if not data["records"]:
        raise ValidationError("There is not enough data to generate this report.")
    return PDFReport.objects.create(
        owner=user,
        child=child,
        days=days,
        end_date=end,
        language=language,
        timezone=zone,
        theme=theme,
        snapshot=data,
        permissions=permissions,
    )


def list_reports(user, child_id):
    authorize(user)
    return PDFReport.objects.filter(owner=user, child_id=child_id)[:30]


def download_report(user, report_id):
    authorize(user)
    report = PDFReport.objects.get(pk=report_id, owner=user)
    authorize(user, report.permissions)
    if report.status != "ready":
        raise ValidationError("The report is not ready.")
    return open_pdf(report.file_name)


def generate_report(report_id):
    token = uuid4()
    rows = PDFReport.objects.filter(pk=report_id, status="queued")
    if not rows.update(status="analyzing", attempt=token, updated_at=timezone.now()):
        return
    active = PDFReport.objects.filter(pk=report_id, attempt=token)
    try:
        report = PDFReport.objects.select_related("owner").get(pk=report_id)
        authorize(report.owner, report.permissions)
        with translation.override(report.language), timezone.override(report.timezone):
            summary = summarize(report.snapshot)
            if not summary:
                raise ValueError("Empty snapshot")
            active.update(status="rendering", updated_at=timezone.now())
            content = render_pdf(report.snapshot, summary, theme=report.theme)
            name = f"{report.id}-{token}.pdf"
            write_pdf(name, content)
            active.update(
                status="ready", file_name=name, error="", updated_at=timezone.now()
            )
    except Exception:
        logging.getLogger(__name__).exception(
            "PDF generation failed for report %s", report_id
        )
        active.update(
            status="failed", error="generation_failed", updated_at=timezone.now()
        )


def dispatch_pending(publish):
    if not settings.CELERY_ENABLED:
        return
    now = timezone.now()
    PDFReport.objects.filter(
        status__in=["analyzing", "rendering"],
        updated_at__lt=now - timedelta(minutes=15),
    ).update(status="queued", attempt=None, dispatched_at=None)
    pending = PDFReport.objects.filter(status="queued").filter(
        Q(dispatched_at=None) | Q(dispatched_at__lt=now - timedelta(minutes=2))
    )[:10]
    for report in pending:
        publish(str(report.id))
        PDFReport.objects.filter(pk=report.id, status="queued").update(
            dispatched_at=now
        )
