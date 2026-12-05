"""Period-based, permission-aware activity projections for reusable charts."""

from datetime import datetime, time, timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from core import models
from .read_model import SOURCES, require_access


def category(kind, label, index):
    colors = getattr(settings, "ACTIVITY_CHART_COLORS", {})
    return {
        "kind": kind,
        "label": str(label),
        "color": colors.get(kind, f"hsl({(153 + index * 137) % 360} 58% 48%)"),
    }


def activity(row, kind, timestamp):
    start = getattr(row, timestamp)
    date_only = not isinstance(start, datetime)
    has_duration = timestamp == "start"
    end = getattr(row, "end", None) if has_duration else start
    ongoing = has_duration and end is None
    return {
        "id": f"{kind}:{row.pk}",
        "kind": kind,
        "label": getattr(row, "name", None) or str(row._meta.verbose_name),
        "start_at": None if date_only else start.isoformat(),
        "end_at": None if date_only or ongoing else end.isoformat(),
        "date": start.isoformat() if date_only else None,
        "ongoing": ongoing,
        "point": not has_duration or end == start,
        "notes": getattr(row, "notes", None) or getattr(row, "note", "") or "",
    }


def chart_data(user, child_id, start_date, end_date):
    require_access(user)
    if end_date < start_date or (end_date - start_date).days > 30:
        raise ValidationError("Choose a period of at most 31 days.")
    if not models.Child.objects.filter(pk=child_id).exists():
        raise models.Child.DoesNotExist
    zone = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.combine(start_date, time.min), zone)
    end = timezone.make_aware(
        datetime.combine(end_date + timedelta(days=1), time.min), zone
    )
    rows, categories = [], []
    sources = (*SOURCES, ("timers", models.Timer, "start", "timer"))
    for index, (kind, model, timestamp, _route) in enumerate(sources):
        if not user.has_perm(f"core.view_{model._meta.model_name}"):
            continue
        categories.append(category(kind, model._meta.verbose_name_plural, index))
        query = model.objects.filter(child_id=child_id)
        if model is models.Timer:
            query = query.filter(active=True, start__lt=end)
        elif timestamp == "start":
            query = query.filter(start__lt=end).filter(
                Q(end__gt=start) | Q(start__gte=start) | Q(end__isnull=True)
            )
        elif timestamp == "date":
            query = query.filter(date__gte=start_date, date__lte=end_date)
        else:
            query = query.filter(time__gte=start, time__lt=end)
        rows.extend(
            activity(row, kind, timestamp) for row in query.order_by(timestamp, "pk")
        )
    categories.extend(
        [
            {
                "kind": "__overlap__",
                "label": str(_("Simultaneous activities")),
                "color": "#a78bfa",
            },
            {
                "kind": "__unrecorded__",
                "label": str(_("Unrecorded time")),
                "color": "#94a3b8",
            },
        ]
    )
    return {
        "activities": rows,
        "categories": categories,
        "time_zone": str(zone),
        "server_now": timezone.now().isoformat(),
    }
