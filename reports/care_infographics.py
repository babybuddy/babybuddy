"""Localized infographic data; numeric band comparison is independent of storage."""

from django.utils.translation import gettext as _, ngettext
from .care_analysis_presentation import number, day
from .care_analysis import band_position, estimate_on


def metric(label, value, detail=""):
    return dict(label=label, value=value, detail=detail)


def growth_metrics(points, analysis, unit, estimated_on=None):
    if not points:
        return []
    latest, value = sorted(points, key=lambda point: point[0])[-1]
    result = [
        metric(_("Latest measurement"), f"{number(value, 2)} {unit}", day(latest))
    ]
    estimated = estimate_on(analysis, estimated_on) if estimated_on else None
    if estimated is not None:
        result.append(
            metric(
                _("Estimated weight"),
                f"{number(estimated, 2)} {unit}",
                day(estimated_on.isoformat()),
            )
        )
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
        source_url="https://www.who.int/"
        + ("toolkits" if kind == "bmi" else "tools")
        + "/child-growth-standards/standards/"
        + {
            "weight": "weight-for-age",
            "height": "length-height-for-age",
            "bmi": "body-mass-index-for-age-bmi-for-age",
        }[kind],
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


def feeding_visual(analysis, latest, duration_formatter=None):
    metrics = []
    comparison = None
    if analysis:
        metrics.append(
            metric(
                _("Latest breastfeeding"),
                (
                    duration_formatter(analysis["seconds"])
                    if duration_formatter
                    else _("%(value)s min")
                    % {"value": number(analysis["seconds"] / 60, 1)}
                ),
                day(latest),
            )
        )
        if analysis["count"]:
            metrics.append(
                metric(
                    _("Median · previous 7 days"),
                    (
                        duration_formatter(analysis["median"])
                        if duration_formatter
                        else _("%(value)s min")
                        % {"value": number(analysis["median"] / 60, 1)}
                    ),
                    _("Latest session excluded"),
                )
            )
            metrics.append(
                metric(
                    _("Central 50% of durations"),
                    (
                        (
                            _("%(lower)s–%(upper)s")
                            % {
                                "lower": duration_formatter(analysis["q1"]),
                                "upper": duration_formatter(analysis["q3"]),
                            }
                        )
                        if duration_formatter
                        else _("%(lower)s–%(upper)s min")
                        % {
                            "lower": number(analysis["q1"] / 60, 1),
                            "upper": number(analysis["q3"] / 60, 1),
                        }
                    ),
                    ngettext(
                        "%(count)s previous session",
                        "%(count)s previous sessions",
                        analysis["count"],
                    )
                    % {"count": number(analysis["count"])},
                )
            )
            lower, upper = analysis["q1"], analysis["q3"]
            label = (
                _("Below the central range")
                if analysis["seconds"] < lower
                else (
                    _("Above the central range")
                    if analysis["seconds"] > upper
                    else _("Within the central range")
                )
            )
            comparison = dict(
                title=_("Previous 7 days · personal history"),
                status="history-band",
                label=label,
                lower=(
                    (_("Q1 · %(value)s") % {"value": duration_formatter(lower)})
                    if duration_formatter
                    else _("Q1 · %(value)s min") % {"value": number(lower / 60, 1)}
                ),
                upper=(
                    (_("Q3 · %(value)s") % {"value": duration_formatter(upper)})
                    if duration_formatter
                    else _("Q3 · %(value)s min") % {"value": number(upper / 60, 1)}
                ),
                position=(
                    band_position(analysis["seconds"], lower, upper)
                    if upper > lower
                    else None
                ),
                description=_(
                    "%(used)s sessions used; %(excluded)s outlier durations excluded. This is the child's history, not a WHO reference or a measure of milk intake."
                )
                % {
                    "used": number(analysis["count"]),
                    "excluded": number(analysis["excluded_count"]),
                },
                source_label=_("Statistical method (NIST)"),
                source_url="https://www.itl.nist.gov/div898/handbook/eda/section3/boxplot.htm",
            )
    return metrics, comparison
