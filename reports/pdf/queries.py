"""Permission-filtered snapshot boundary for narrative reports."""

from datetime import datetime, time, timedelta
from math import isfinite
from zoneinfo import ZoneInfo
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from django.utils.formats import number_format
from django.utils.translation import gettext as _
from babybuddy.models import access_expired
from core import models
from core.measurement_units import convert, UNITS, LABELS
from core.measurement_forms import preferred_unit
from core.measurement_presentation import QUANTITIES
from custom_activities.models import ActivityEntry
from reports.bmi_estimates import estimates
from reports.growth import KINDS, curves
from .domain import period
from reports.milestones import append_snapshot
from reports.feeding_summary_queries import feeding_summary
from reports.care_analysis_queries import care_insights
from .duration import duration_label

SOURCES = (
    ("Feeding", "start", "Feeding"),
    ("Sleep", "start", "Sleep"),
    ("DiaperChange", "time", "Diaper Changes"),
    ("Bath", "time", "Baths"),
    ("Pumping", "start", "Pumping"),
    ("TummyTime", "start", "Tummy Time"),
    ("Medication", "time", "Medication"),
    ("Incident", "time", "Incidents"),
    ("Note", "time", "Notes"),
    ("Weight", "date", "Weight"),
    ("Height", "date", "Height"),
    ("HeadCircumference", "date", "Head Circumference"),
    ("Temperature", "time", "Temperature"),
)


def authorize(user, permissions=()):
    if (
        not user.is_active
        or access_expired(user)
        or not user.has_perms(["core.view_child", *permissions])
    ):
        raise PermissionDenied


def snapshot(user, child, days, end, zone):
    start, end = period(end, days)
    tz = ZoneInfo(zone)
    lower = datetime.combine(start, time.min, tz)
    upper = datetime.combine(end + timedelta(days=1), time.min, tz)
    result = {
        "child": str(child),
        "start": start.isoformat(),
        "end": end.isoformat(),
        "days": days,
        "records": [],
    }
    permissions = []
    for model_name, field, label in SOURCES:
        permission = f"core.view_{model_name.lower()}"
        if not user.has_perm(permission):
            continue
        model = getattr(models, model_name)
        is_date = field == "date"
        rows = model.objects.filter(
            child=child,
            **{
                f"{field}__gte": start if is_date else lower,
                f"{field}__lt": end + timedelta(days=1) if is_date else upper,
            },
        ).order_by(field, "pk")
        if model_name == "Incident":
            rows = rows.select_related("situation")
        for row in rows:
            at = getattr(row, field)
            at = (
                datetime.combine(at, time.min, tz)
                if is_date
                else timezone.localtime(at, tz)
            )
            detail = getattr(row, "notes", "") or ""
            value, unit = None, ""
            measurement_value, measurement_unit = None, ""
            if model_name in ("Sleep", "TummyTime") and row.end:
                # Clip at the chosen period boundaries; never count future time.
                value = max(
                    0,
                    (
                        min(row.end.timestamp(), upper.timestamp())
                        - max(row.start.timestamp(), lower.timestamp())
                    )
                    / 3600,
                )
                unit = "h"
            if model_name == "Feeding" and getattr(row, "foods", None) is not None:
                from core.food_display import food_details

                foods = "; ".join(food_details(row, user))
                if foods:
                    detail = f"{_('Foods')}: {foods}. {detail}"
            if model_name == "Feeding" and row.amount is not None:
                from core.feeding_quantity_display import amount_display

                detail = f"{amount_display(row, user)}. {detail}"
            if model_name == "Incident":
                detail = f"{row.situation}: {detail}"
            if model_name == "Medication":
                detail = f"{row.name}: {number_format(row.dosage) if row.dosage is not None else ''} {row.get_dosage_unit_display()}. {detail}"
            if model_name == "Note":
                detail = row.note
            if model_name in ("Weight", "Height", "HeadCircumference", "Temperature"):
                field_name = {"HeadCircumference": "head_circumference"}.get(
                    model_name, model_name.lower()
                )
                measurement = getattr(row, field_name)
                quantity = QUANTITIES[field_name]
                if (
                    row.unit not in UNITS[quantity]
                    or measurement is None
                    or not isfinite(measurement)
                    or measurement <= 0
                ):
                    continue
                target = preferred_unit(user, quantity)
                measurement_value = convert(measurement, row.unit, target, quantity)
                measurement_unit = LABELS[target]
                detail = f"{number_format(measurement_value, 2)} {measurement_unit}"
            result["records"].append(
                {
                    "kind": label,
                    "day": at.date().isoformat(),
                    "hour": at.hour,
                    "value": value,
                    "unit": unit,
                    "detail": detail[:600],
                    "measurement": measurement_value,
                    "measurement_unit": measurement_unit,
                }
            )
            if model_name == "Incident":
                result["records"][-1]["incident"] = dict(
                    at=at.isoformat(),
                    situation=str(row.situation),
                    intensity=row.get_intensity_display() or _("Not specified"),
                    notes=row.notes,
                )
            if permission not in permissions:
                permissions.append(permission)
    permission = "custom_activities.view_activityentry"
    if user.has_perm(permission):
        rows = (
            ActivityEntry.objects.filter(
                child=child,
                started_at__gte=lower,
                started_at__lt=upper,
                ended_at__isnull=False,
            )
            .select_related("revision")
            .order_by("started_at", "pk")
        )
        for row in rows:
            at = timezone.localtime(row.started_at, tz)
            areas = ", ".join(a["name"] for a in row.revision.area_snapshot)
            result["records"].append(
                {
                    "kind": "Activities and discoveries",
                    "day": at.date().isoformat(),
                    "hour": at.hour,
                    "value": max(
                        0,
                        (
                            min(row.ended_at.timestamp(), upper.timestamp())
                            - row.started_at.timestamp()
                        )
                        / 3600,
                    ),
                    "unit": "h",
                    "detail": f"{row.revision.name} ({areas})"[:600],
                }
            )
            if permission not in permissions:
                permissions.append(permission)
    if user.has_perms(["core.view_weight", "core.view_height"]):
        for item in estimates(user, child.pk, start, end):
            result["records"].append(
                {
                    "kind": "Estimated BMI",
                    "day": item["at"][:10],
                    "hour": 0,
                    "value": None,
                    "unit": "",
                    "measurement": item["value"],
                    "measurement_unit": "kg/m²",
                    "detail": f'{number_format(item["value"], 2)} kg/m²',
                }
            )
            for permission in ("core.view_weight", "core.view_height"):
                if permission not in permissions:
                    permissions.append(permission)
    if user.has_perm("core.view_feeding"):
        with timezone.override(zone):
            food_summary = feeding_summary(
                user, child.pk, days, end, include_breakdown=True
            )
        if food_summary["count"] or food_summary["breast_seconds"]:
            result["feeding_summary"] = food_summary
            if "core.view_feeding" not in permissions:
                permissions.append("core.view_feeding")
    with timezone.override(zone):
        result["insights"] = care_insights(
            user, child.pk, end, duration_formatter=duration_label
        )
    for section in result["insights"]:
        required = (
            ["core.view_weight", "core.view_height"]
            if section["kind"] == "bmi"
            else [f"core.view_{section['kind']}"]
        )
        for permission in required:
            if permission not in permissions:
                permissions.append(permission)
    append_snapshot(user, child, start, end, result, permissions)
    result["records"].sort(key=lambda row: (row["day"], row["hour"]))
    result["growth"] = {}
    for kind, (_model, _field, label) in KINDS.items():
        points = [
            r
            for r in result["records"]
            if r["kind"] == label and r.get("measurement") is not None
        ]
        if points:
            unit = (
                "kg/m²"
                if kind == "bmi"
                else preferred_unit(user, "weight" if kind == "weight" else "length")
            )
            result["growth"][label] = curves(child, kind, start, end, unit)
    result["reference_sex"] = getattr(child, "sex", "")
    birth, due = getattr(child, "birth_date", None), getattr(child, "due_date", None)
    result["corrected_age"] = bool(birth and due and due > birth)
    return result, permissions
