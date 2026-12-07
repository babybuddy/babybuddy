"""Localized narratives shared by web, Android and PDF."""

from datetime import date
from django.utils.formats import date_format, number_format
from django.utils.translation import gettext as _, ngettext


def number(value, digits=0):
    """Round floating-point arithmetic before Django localization truncates digits."""
    return number_format(round(value, digits), digits)


def day(value):
    return date_format(date.fromisoformat(value[:10]), "SHORT_DATE_FORMAT")


def growth_section(kind, analysis, unit):
    title = _("Weight") if kind == "weight" else _("Height")
    if analysis is None:
        return dict(
            kind=kind,
            title=title,
            paragraphs=[
                _(
                    "At least two valid measurements on different dates are needed to describe change and estimate a future value."
                )
            ],
        )
    a = analysis
    change = (
        _("Increase")
        if a["delta"] > 0
        else _("Decrease") if a["delta"] < 0 else _("No change")
    )
    paragraphs = [
        _(
            "%(change)s: %(delta)s %(unit)s (%(percent)s%%), from %(before)s %(unit)s on %(previous)s to %(after)s %(unit)s on %(latest)s."
        )
        % dict(
            change=change,
            delta=number(abs(a["delta"]), 2),
            unit=unit,
            percent=number(abs(a["percent"]), 1),
            before=number(a["before"], 2),
            after=number(a["after"], 2),
            previous=day(a["previous"]),
            latest=day(a["latest"]),
        ),
        _("Average change per day: %(value)s %(unit)s.")
        % dict(value=number(a["daily"], 3), unit=unit),
    ]
    if a["projected"] is not None:
        paragraphs.append(
            _(
                "If this rate continued for 30 days after the latest measurement: %(value)s %(unit)s on %(date)s."
            )
            % dict(
                value=number(a["projected"], 2),
                unit=unit,
                date=day(a["projected_on"]),
            )
        )
    else:
        paragraphs.append(_("This rate does not produce a usable future estimate."))
    paragraphs.append(
        _(
            "This is a linear extrapolation of two recorded measurements, not a growth target or a clinical prediction. Measurement variation can affect the result."
        )
    )
    return dict(kind=kind, title=title, paragraphs=paragraphs)


def feeding_section(analysis, latest=None, duration_formatter=None):
    paragraphs = []
    if analysis is None:
        paragraphs.append(_("No completed breastfeeding recorded."))
    else:
        paragraphs.append(
            (
                _("Latest breastfeeding: %(duration)s on %(date)s.")
                % dict(
                    duration=duration_formatter(analysis["seconds"]), date=day(latest)
                )
            )
            if duration_formatter
            else _("Latest breastfeeding: %(minutes)s min on %(date)s.")
            % dict(minutes=number(analysis["seconds"] / 60, 1), date=day(latest))
        )
        count = analysis["count"]
        if count:
            if analysis["seconds"] < analysis["minimum"]:
                paragraphs.append(
                    _("The latest duration is below the range of previous sessions.")
                )
            elif analysis["seconds"] > analysis["maximum"]:
                paragraphs.append(
                    _("The latest duration is above the range of previous sessions.")
                )
            else:
                paragraphs.append(
                    _("The latest duration is within the range of previous sessions.")
                )
            paragraphs.append(
                ngettext(
                    "Duration percentile: %(percentile)s, compared with %(count)s previous breastfeeding session.",
                    "Duration percentile: %(percentile)s, compared with %(count)s previous breastfeeding sessions.",
                    count,
                )
                % dict(
                    percentile=number(analysis["percentile"], 1),
                    count=number(count),
                )
            )
            paragraphs.append(
                (
                    _("Previous durations ranged from %(minimum)s to %(maximum)s.")
                    % dict(
                        minimum=duration_formatter(analysis["minimum"]),
                        maximum=duration_formatter(analysis["maximum"]),
                    )
                )
                if duration_formatter
                else _("Previous durations ranged from %(minimum)s to %(maximum)s min.")
                % dict(
                    minimum=number(analysis["minimum"] / 60, 1),
                    maximum=number(analysis["maximum"] / 60, 1),
                )
            )
            paragraphs.append(
                _(
                    "The comparison uses the 7 days before the latest session, excluding that session. Equal durations receive the midpoint rank. This describes the child's history, not milk intake or nutritional adequacy."
                )
            )
            paragraphs.append(
                _(
                    "Outlier durations excluded from this comparison: %(count)s. Records remain in the history."
                )
                % {"count": number(analysis["excluded_count"])}
            )
            paragraphs.append(
                _(
                    "With at least four previous sessions and a nonzero interquartile range, durations below Q1 − 1.5 × IQR or above Q3 + 1.5 × IQR are excluded. Quartiles are then recalculated. Otherwise no outlier filtering is applied. The latest session is always assessed."
                )
            )
        else:
            paragraphs.append(
                _(
                    "No earlier breastfeeding sessions in the preceding 7 days are available for comparison."
                )
            )
    return dict(
        kind="feeding", title=_("Breastfeeding duration"), paragraphs=paragraphs
    )
