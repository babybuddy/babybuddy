"""Shared WHO curves for measurement screens and immutable PDF snapshots."""

from datetime import date, timedelta
from django.utils.translation import gettext as _
from core import models
from core.measurement_forms import preferred_unit
from core.measurement_units import convert
from reports.bmi_estimates import estimates
from reports.insights import figure, series, growth
from reports.references import bundled_reference

KINDS = {
    "weight": ("Weight", "weight", "Weight"),
    "height": ("Height", "height", "Height"),
    "head-circumference": (
        "HeadCircumference",
        "head_circumference",
        "Head Circumference",
    ),
    "bmi": ("BMI", "bmi", "Estimated BMI"),
}


def reference_rows(kind, sex):
    if sex not in ("boy", "girl"):
        return []
    model, field, _label = KINDS[kind]
    if kind in ("bmi", "head-circumference"):
        return bundled_reference(field, sex)
    return [
        {
            "age": row.age_in_days.days,
            **{f"P{p}": getattr(row, f"p{p}_{field}") for p in (3, 15, 50, 85, 97)},
        }
        for row in getattr(models, model + "Percentile")
        .objects.filter(sex=sex)
        .order_by("age_in_days")
    ]


def curves(child, kind, start, end, unit):
    """Clip reference dates to the chart window; never extrapolate source values."""
    birth = getattr(child, "birth_date", None)
    if not birth:
        return []
    due = getattr(child, "due_date", None)
    anchor = due if due and due > birth else birth
    rows = reference_rows(kind, getattr(child, "sex", ""))
    visible = [(anchor + timedelta(days=row["age"]), row) for row in rows]
    visible = [(day, row) for day, row in visible if start <= day <= end]
    if not visible:
        return []
    canonical = "kg" if kind == "weight" else "cm"
    quantity = "weight" if kind == "weight" else "length"
    return [
        series(
            f"P{p}",
            [
                (
                    day.isoformat(),
                    (
                        row[f"P{p}"]
                        if kind == "bmi"
                        else convert(row[f"P{p}"], canonical, unit, quantity)
                    ),
                )
                for day, row in visible
            ],
            mode="lines",
        )
        for p in (3, 15, 50, 85, 97)
    ]


def chart(user, child_id, kind):
    from reports.pdf.queries import authorize

    model, field, label = KINDS[kind]
    permissions = (
        ["core.view_weight", "core.view_height"]
        if kind == "bmi"
        else [f"core.view_{model.lower()}"]
    )
    authorize(user, permissions)
    child = models.Child.objects.get(pk=child_id)
    unit = (
        "kg/m²"
        if kind == "bmi"
        else preferred_unit(user, "weight" if kind == "weight" else "length")
    )
    if kind == "bmi":
        points = estimates(user, child_id)
        result = figure(
            (
                [series(_("BMI"), [(p["at"], p["value"]) for p in points])]
                if points
                else []
            ),
            _("BMI"),
            unit,
        )
    else:
        result = growth(
            list(getattr(models, model).objects.filter(child=child)),
            field,
            _(label),
            child,
            [],
            unit,
        )
    dates = [
        date.fromisoformat(value[:10])
        for trace in result["data"]
        for value in trace["x"]
    ]
    if dates:
        start, end = min(dates), max(dates)
        if start == end:
            start, end = start - timedelta(days=15), end + timedelta(days=15)
        result["data"].extend(curves(child, kind, start, end, unit))
    result["reference_missing"] = getattr(child, "sex", "") not in ("boy", "girl")
    result["reference_sex"] = "" if result["reference_missing"] else child.sex
    result["corrected_age"] = bool(
        child.due_date and child.birth_date and child.due_date > child.birth_date
    )
    return result
