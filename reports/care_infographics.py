"""Localized infographic data; numeric band comparison is independent of storage."""

from django.utils.translation import gettext as _, ngettext
from .care_analysis_presentation import number, day
from .care_analysis import band_position


def metric(label, value, detail=""):
    return dict(label=label, value=value, detail=detail)


def growth_metrics(points, analysis, unit):
    if not points:
        return []
    latest, value = sorted(points, key=lambda point: point[0])[-1]
    result = [
        metric(_("Latest measurement"), f"{number(value, 2)} {unit}", day(latest))
    ]
    if analysis:
        delta = analysis["delta"]
        label = (
            _("Increase")
            if delta > 0
            else _("Decrease") if delta < 0 else _("No change")
        )
        result.append(
            metric(
                label,
                f"{number(abs(delta), 2)} {unit}",
                ngettext(
                    "%(percent)s%% over %(days)s day",
                    "%(percent)s%% over %(days)s days",
                    analysis["days"],
                )
                % dict(
                    percent=number(abs(analysis["percent"]), 1),
                    days=number(analysis["days"]),
                ),
            )
        )
        if analysis["projected"] is not None:
            result.append(
                metric(
                    _("30-day estimate"),
                    f'{number(analysis["projected"], 2)} {unit}',
                    day(analysis["projected_on"]),
                )
            )
    return result


def who_comparison(kind, value, bounds, age, corrected, sex, reason=""):
    """Present a descriptive P3–P97 band, never a nutritional diagnosis."""
    result = dict(
        title=_("WHO reference · P3–P97"),
        status="unavailable",
        label=_("Reference unavailable"),
        lower="",
        upper="",
        position=None,
        description=reason,
        source_label=_("WHO Child Growth Standards"),
        source_url="https://www.who.int/tools/child-growth-standards/standards/"
        + ("weight-for-age" if kind == "weight" else "length-height-for-age"),
    )
    if not bounds:
        return result
    lower, upper, unit = bounds
    status = "below" if value < lower else "above" if value > upper else "within"
    labels = {
        "below": _("Below the reference band"),
        "above": _("Above the reference band"),
        "within": _("Within the reference band"),
    }
    description = ngettext(
        "%(sex)s · %(age)s day at measurement. The P3–P97 band is descriptive, not a diagnosis.",
        "%(sex)s · %(age)s days at measurement. The P3–P97 band is descriptive, not a diagnosis.",
        age,
    ) % dict(sex=_("Boys") if sex == "boy" else _("Girls"), age=number(age))
    if corrected:
        description += " " + _("Corrected age, using the due date.")
    if kind == "weight":
        description += " " + _("Weight-for-age alone does not assess overweight.")
    else:
        description += " " + (
            _(
                "Reference assumes recumbent length up to 730 days; measurement posture is not recorded."
            )
            if age <= 730
            else _(
                "Reference assumes standing height from 731 days; measurement posture is not recorded."
            )
        )
    result.update(
        status=status,
        label=labels[status],
        lower=f"P3 · {number(lower, 2)} {unit}",
        upper=f"P97 · {number(upper, 2)} {unit}",
        position=band_position(value, lower, upper),
        description=description,
    )
    return result


def feeding_visual(analysis, latest):
    metrics = []
    comparison = None
    if analysis:
        metrics.append(
            metric(
                _("Latest breastfeeding"),
                _("%(value)s min") % {"value": number(analysis["seconds"] / 60, 1)},
                day(latest),
            )
        )
        if analysis["count"]:
            metrics.append(
                metric(
                    _("Duration percentile"),
                    number(analysis["percentile"], 1),
                    _("Personal history"),
                )
            )
            metrics.append(
                metric(
                    _("Previous sessions"),
                    number(analysis["count"]),
                    _("Latest session excluded"),
                )
            )
            comparison = dict(
                title=_("Personal history · not a WHO reference"),
                status="history",
                label=_("Duration percentile: %(value)s")
                % {"value": number(analysis["percentile"], 1)},
                lower="P0",
                upper="P100",
                position=analysis["percentile"],
                description=ngettext(
                    "Compared with %(count)s previous session. Duration does not measure milk intake.",
                    "Compared with %(count)s previous sessions. Duration does not measure milk intake.",
                    analysis["count"],
                )
                % {"count": number(analysis["count"])},
                source_label="",
                source_url="",
            )
    return metrics, comparison
