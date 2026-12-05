"""Read the existing daily WHO percentile table for one measurement."""

from datetime import date, timedelta
from django.utils.translation import gettext as _
from core import models
from core.measurement_units import convert
from .care_infographics import who_comparison


def comparison(child, kind, latest, unit):
    birth = getattr(child, "birth_date", None)
    due = getattr(child, "due_date", None)
    sex = getattr(child, "sex", "")
    corrected = bool(birth and due and due > birth)
    age = None
    bounds = None
    value = latest[1] if latest else None
    reason = _("Record a valid measurement to compare with WHO references.")
    if latest:
        reason = _("Birth date and a boy/girl growth reference are required.")
        if birth and sex in ("boy", "girl"):
            age = (
                date.fromisoformat(latest[0][:10]) - (due if corrected else birth)
            ).days
            reason = _(
                "WHO reference unavailable for this age (supported: 0–1856 days)."
            )
            if 0 <= age <= 1856:
                model = (
                    models.WeightPercentile
                    if kind == "weight"
                    else models.HeightPercentile
                )
                row = model.objects.filter(
                    sex=sex, age_in_days=timedelta(days=age)
                ).first()
                reason = _("WHO reference data is unavailable for this measurement.")
                if row:
                    canonical, quantity = (
                        ("kg", "weight") if kind == "weight" else ("cm", "length")
                    )
                    bounds = (
                        convert(getattr(row, f"p3_{kind}"), canonical, unit, quantity),
                        convert(getattr(row, f"p97_{kind}"), canonical, unit, quantity),
                        unit,
                    )
    return who_comparison(kind, value, bounds, age, corrected, sex, reason)
