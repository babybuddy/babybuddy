"""Permission-aware read models shared by the modern dashboard endpoints."""

from datetime import datetime, time

from django.core.exceptions import PermissionDenied
from django.utils import timezone, formats
from django.utils.translation import gettext as _

from babybuddy.models import access_expired
from core.measurement_presentation import QUANTITIES, display_value
from core import models
from dashboard.breast_side import latest_breast, side_details
from dashboard.activity_recency import latest_activities

SOURCES = (
    ("baths", models.Bath, "time", "bath"),
    ("incidents", models.Incident, "time", "incident"),
    ("feedings", models.Feeding, "start", "feeding"),
    ("changes", models.DiaperChange, "time", "diaperchange"),
    ("sleep", models.Sleep, "start", "sleep"),
    ("medication", models.Medication, "time", "medication"),
    ("pumping", models.Pumping, "start", "pumping"),
    ("tummy-times", models.TummyTime, "start", "tummytime"),
    ("weight", models.Weight, "date", "weight"),
    ("height", models.Height, "date", "height"),
    ("head-circumference", models.HeadCircumference, "date", "head-circumference"),
    ("bmi", models.BMI, "date", "bmi"),
    ("temperature", models.Temperature, "time", "temperature"),
    ("notes", models.Note, "time", "note"),
)
VALUE_FIELDS = (
    "reusable",
    "rash_cream",
    "rash_severity",
    "intensity",
    "situation",
    "type",
    "method",
    "amount",
    "wet",
    "solid",
    "color",
    "nap",
    "weight",
    "height",
    "head_circumference",
    "bmi",
    "temperature",
    "name",
    "dosage",
    "dosage_unit",
    "milestone",
)


def require_access(user):
    if (
        not user.is_active
        or access_expired(user)
        or not user.has_perm("core.view_child")
    ):
        raise PermissionDenied


def record_data(instance, kind, timestamp, route, can_change=True, user=None):
    at = getattr(instance, timestamp)
    if not isinstance(at, datetime):
        at = timezone.make_aware(
            datetime.combine(at, getattr(instance, "measured_time", None) or time(12))
        )
    from dashboard.simultaneous_pumping import expression_details

    details = side_details(instance) + expression_details(instance, user)
    for name in VALUE_FIELDS:
        if (
            name == "amount"
            and kind == "feedings"
            and instance.method in ("left breast", "right breast", "both breasts")
        ):
            continue
        value = getattr(instance, name, None)
        if value is None or value == "":
            continue
        field = instance._meta.get_field(name)
        display = getattr(instance, f"get_{name}_display", lambda: value)()
        if name == "amount" and kind in ("feedings", "pumping"):
            display = formats.number_format(value)
            if kind == "feedings":
                from core.feeding_quantity_display import amount_display

                display = amount_display(instance, user)
        if name in QUANTITIES:
            display = display_value(instance, name, user)
        if isinstance(value, bool):
            display = _("Yes") if value else _("No")
        details.append({"label": str(field.verbose_name), "value": str(display)})
    if kind == "feedings" and getattr(instance, "foods", None) is not None:
        from core.food_display import food_details

        foods = "; ".join(food_details(instance, user))
        if foods:
            details.append({"label": str(_("Foods")), "value": foods})
    duration = getattr(instance, "duration", None)
    return {
        "id": f"{kind}:{instance.pk}",
        "child_id": instance.child_id,
        "kind": kind,
        "label": str(instance._meta.verbose_name),
        "at": at.isoformat(),
        "duration_seconds": int(duration.total_seconds()) if duration else 0,
        "notes": getattr(instance, "notes", None)
        or getattr(instance, "note", "")
        or "",
        "tags": list(instance.tags.names()),
        "details": details,
        "edit_path": (
            f"/{'tummy-time' if kind == 'tummy-times' else kind}/{instance.pk}/"
            if can_change
            else None
        ),
    }


def dashboard_data(user, child_id=None):
    require_access(user)
    now = timezone.now()
    children = [
        {
            "id": child.pk,
            "name": f"{child.first_name} {child.last_name}".strip(),
            "birth_date": child.birth_date.isoformat(),
            "picture": child.picture.url if child.picture else None,
            "slug": child.slug,
            "breastfeeding": latest_breast(user, child.pk),
            "feeding_interval_minutes": child.feeding_interval_minutes,
            "diaper_daily_target": child.diaper_daily_target,
            "diaper_interval_minutes": child.diaper_interval_minutes,
        }
        for child in models.Child.objects.order_by("first_name", "pk")
    ]
    if child_id is not None and child_id not in {child["id"] for child in children}:
        raise models.Child.DoesNotExist
    records = []
    categories = []
    total = 0
    for kind, model, timestamp, route in SOURCES:
        if not user.has_perm(f"core.view_{model._meta.model_name}"):
            continue
        queryset = model.objects.all()
        if child_id is not None:
            queryset = queryset.filter(child_id=child_id)
        total += queryset.count()
        records.extend(
            record_data(
                row,
                kind,
                timestamp,
                route,
                user.has_perm(f"core.change_{model._meta.model_name}"),
                user=user,
            )
            for row in queryset.order_by(f"-{timestamp}", "-pk").prefetch_related(
                "tags"
            )[:500]
        )
        categories.append(
            {
                "kind": kind,
                "label": str(model._meta.verbose_name_plural),
                "can_add": user.has_perm(f"core.add_{model._meta.model_name}"),
                "add_path": f"/{'tummy-time' if kind == 'tummy-times' else kind}/add/",
            }
        )
    records.sort(key=lambda row: datetime.fromisoformat(row["at"]), reverse=True)
    return {
        "children": children,
        "records": records,
        "categories": categories,
        "total": total,
        "truncated": total > len(records),
        "server_now": now.isoformat(),
        "latest_activities": latest_activities(user, now, child_id),
    }
