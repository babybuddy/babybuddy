"""Source-aware BMI cards, shared by summaries, reports and PDF snapshots."""

from datetime import date
from django.utils.translation import gettext as _
from core import models
from core.measurement_forms import preferred_unit
from core.measurement_units import convert
from .measurements import bmi_observations
from .references import bundled_reference
from .care_infographics import metric, who_comparison
from .care_analysis_presentation import number, day


def bmi_insight(user, child, cutoff):
    observations = bmi_observations(
        models.Weight.objects.filter(child=child, date__lte=cutoff),
        models.Height.objects.filter(child=child, date__lte=cutoff),
    )
    latest = observations[-1] if observations else None
    section = dict(
        kind="bmi",
        title=_("Estimated BMI"),
        paragraphs=[],
        metrics=[],
        comparison=bmi_reference(child, latest),
        details_label=_("How to read these numbers"),
    )
    if not latest:
        section["paragraphs"] = [
            _(
                "Record valid weight and length/height measurements no more than five days apart to estimate BMI."
            )
        ]
        return section
    metrics = [
        metric(
            _("Estimated BMI"), f'{number(latest["value"], 2)} kg/m²', day(latest["at"])
        )
    ]
    for field, quantity, canonical, label in [
        ("weight", "weight", "kg", _("Weight used")),
        ("height", "length", "cm", _("Length/height used")),
    ]:
        unit = preferred_unit(user, quantity)
        value = convert(latest[field], canonical, unit, quantity)
        metrics.append(
            metric(label, f"{number(value, 2)} {unit}", day(latest[f"{field}_at"]))
        )
    section["metrics"] = metrics
    section["paragraphs"] = [
        _(
            "BMI = weight in kilograms / length or height in meters squared. This estimate uses the source measurements shown above."
        ),
        _(
            "The application pairs measurements up to five days apart, preferring the same day and then the nearest date. This matching window is not a WHO recommendation."
        ),
        _(
            "Source measurements are %(days)s calendar days apart. Measurements from different days are an approximation, not a simultaneous assessment."
        )
        % {"days": number(latest["days_apart"])},
        _(
            "Measurement posture is not recorded, so no automatic 0.7 cm standing/lying correction is applied. The reference comparison is descriptive and does not diagnose nutritional status."
        ),
    ]
    return section


def bmi_reference(child, latest):
    birth, due, sex = child.birth_date, child.due_date, child.sex
    corrected = bool(birth and due and due > birth)
    age, bounds = None, None
    reason = _("Record a valid measurement to compare with WHO references.")
    if latest:
        reason = _("Birth date and a boy/girl growth reference are required.")
        if birth and sex in ("boy", "girl"):
            age = (
                date.fromisoformat(latest["at"][:10]) - (due if corrected else birth)
            ).days
            reason = _(
                "WHO reference unavailable for this age (supported: 0–1856 days)."
            )
            if 0 <= age <= 1856:
                row = next(
                    (row for row in bundled_reference("bmi", sex) if row["age"] == age),
                    None,
                )
                reason = _("WHO reference data is unavailable for this measurement.")
                if row:
                    bounds = (row["P3"], row["P97"], "kg/m²")
    return who_comparison(
        "bmi", latest["value"] if latest else None, bounds, age, corrected, sex, reason
    )
