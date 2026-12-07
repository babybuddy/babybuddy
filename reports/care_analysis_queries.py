"""Permission-aware historical analysis with an explicit date cutoff."""

from datetime import datetime, time, timedelta
from django.core.exceptions import PermissionDenied
from django.db.models import F
from django.utils import timezone
from babybuddy.models import access_expired
from core import models
from core.measurement_forms import preferred_unit
from core.measurement_units import convert
from reports.measurements import normalized, measurement_date
from reports.feeding_summary import BREAST_METHODS
from .care_analysis import growth_change, feeding_comparison
from .care_analysis_presentation import growth_section, feeding_section
from .care_infographics import growth_metrics, feeding_visual
from .who_comparison_queries import comparison
from .bmi_care_insights import bmi_insight
from django.utils.translation import gettext as _


def growth_insight(user, child, kind, cutoff):
    model = models.Weight if kind == "weight" else models.Height
    quantity = "weight" if kind == "weight" else "length"
    canonical = "kg" if kind == "weight" else "cm"
    unit = preferred_unit(user, quantity)
    rows = model.objects.filter(child=child, date__lte=cutoff).order_by("date", "pk")
    points = []
    for row in rows:
        value = normalized(getattr(row, kind), row.unit, weight=kind == "weight")
        if value is not None:
            points.append(
                (measurement_date(row), convert(value, canonical, unit, quantity))
            )
    analysis = growth_change(points)
    section = growth_section(kind, analysis, unit)
    section["metrics"] = growth_metrics(
        points, analysis, unit, estimated_on=cutoff if kind == "weight" else None
    )
    section["comparison"] = comparison(
        child,
        kind,
        sorted(points, key=lambda point: point[0])[-1] if points else None,
        unit,
    )
    section["details_label"] = _("How to read these numbers")
    return section


def breast_insight(child, cutoff, duration_formatter=None):
    upper = timezone.make_aware(datetime.combine(cutoff + timedelta(days=1), time.min))
    eligible = models.Feeding.objects.filter(
        child=child,
        method__in=BREAST_METHODS,
        end__lt=upper,
        end__lte=timezone.now(),
        end__gt=F("start"),
    ).order_by("-end", "-pk")
    current = eligible.first()
    rows = []
    if current:
        previous = eligible.filter(
            end__gte=current.end - timedelta(days=7), end__lte=current.end
        ).exclude(pk=current.pk)
        rows = [current, *previous]
    analysis = feeding_comparison(
        [(row.end - row.start).total_seconds() for row in rows]
    )
    latest = timezone.localtime(rows[0].end).date().isoformat() if rows else None
    section = feeding_section(analysis, latest, duration_formatter)
    section["metrics"], section["comparison"] = feeding_visual(
        analysis, latest, duration_formatter
    )
    section["details_label"] = _("How to read these numbers")
    return section


def care_insights(user, child_id, end_date=None, *, duration_formatter=None):
    if (
        not user.is_active
        or access_expired(user)
        or not user.has_perm("core.view_child")
    ):
        raise PermissionDenied
    child = models.Child.objects.get(pk=child_id)
    cutoff = min(end_date or timezone.localdate(), timezone.localdate())
    sections = []
    for kind in ("weight", "height"):
        if user.has_perm(f"core.view_{kind}"):
            sections.append(growth_insight(user, child, kind, cutoff))
    if user.has_perm("core.view_feeding"):
        sections.append(breast_insight(child, cutoff, duration_formatter))
    if user.has_perm("core.view_weight") and user.has_perm("core.view_height"):
        sections.append(bmi_insight(user, child, cutoff))
    return sections
