"""Attach the existing WHO age references without changing BMI observations."""

from datetime import date, timedelta
from types import SimpleNamespace
from django.utils.translation import gettext as _
from reports.growth import curves


def add_reference(result, child, reference):
    sex = getattr(child, "sex", "") if reference == "auto" else reference
    sex = sex if sex in ("boy", "girl") else ""
    result["reference_sex"] = sex
    result["reference_missing"] = reference == "auto" and not sex
    dates = [
        date.fromisoformat(value[:10])
        for trace in result["data"]
        for value in trace["x"]
    ]
    if not sex or not dates:
        return result
    start, end = min(dates), max(dates)
    if start == end:
        start, end = start - timedelta(days=15), end + timedelta(days=15)
    profile = SimpleNamespace(
        sex=sex, birth_date=child.birth_date, due_date=child.due_date
    )
    references = curves(profile, "bmi", start, end, "kg/m²")
    result["data"].extend(references)
    if (
        references
        and child.due_date
        and child.birth_date
        and child.due_date > child.birth_date
    ):
        result["layout"]["title"]["text"] += " — " + _(
            "Percentiles plotted by corrected age"
        )
    return result
