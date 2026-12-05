"""Escaped, localized feeding metrics and repeatable food tables for PDFs."""

from datetime import date
from html import escape
from django.utils.formats import date_format, number_format
from django.utils.translation import gettext as _


def quantity(value):
    if value is None:
        return "-"
    amount = round(value["value"], 6)
    return f'{number_format(int(amount) if amount == int(amount) else amount)} {value["unit"]}'


def feeding_metrics(summary):
    if not summary:
        return ""
    metrics = [
        (_("Feedings started in the period"), number_format(summary["count"])),
        (_("Different foods"), number_format(summary["food_count"])),
        (
            _("Breastfeeding time"),
            (
                (
                    _("%(minutes)s min")
                    % {"minutes": number_format(summary["breast_seconds"] / 60, 1)}
                )
                if summary["breast_count"] or summary["breast_seconds"]
                else _("Not recorded")
            ),
        ),
        (_("Recorded volume"), quantity(summary["volume"])),
        (_("Recorded weight"), quantity(summary["weight"])),
    ]
    parts = ['<div class="feeding-metrics">']
    for label, value in metrics:
        parts.append(
            f'<div class="feeding-metric"><span>{escape(label)}</span><strong>{escape(value)}</strong></div>'
        )
    parts.append("</div>")
    if summary["unspecified_count"]:
        parts.append(
            '<p class="small">'
            + escape(_("Amounts with unknown units are excluded from totals."))
            + "</p>"
        )
    return "".join(parts)


def feeding_html(summary):
    if not summary or not summary["foods"]:
        return ""
    parts = [food_highlights(summary)]
    parts.append(
        "<h3>"
        + escape(_("Foods in this period"))
        + '</h3><table class="food-table"><thead><tr>'
    )
    headers = [
        _("Food item"),
        _("Uses / days"),
        _("Recorded quantity"),
        _("Average rating"),
        _("Last recorded"),
    ]
    parts.extend("<th>" + escape(label) + "</th>" for label in headers)
    parts.append("</tr></thead><tbody>")
    for food in summary["foods"]:
        amounts = [
            quantity(food[kind])
            for kind in ("volume", "weight")
            if food[kind] is not None
        ]
        rating = (
            (
                _("%(rating)s/5 · Ratings: %(count)s")
                % {
                    "rating": number_format(food["rating"], 1),
                    "count": number_format(food["rating_count"]),
                }
            )
            if food["rating"] is not None
            else _("Not rated")
        )
        cells = [
            food["name"],
            f'{number_format(food["uses"])} / {number_format(food["days_used"])}',
            " + ".join(amounts) or "-",
            rating,
            date_format(date.fromisoformat(food["last_day"]), "SHORT_DATE_FORMAT"),
        ]
        parts.append(
            "<tr>"
            + "".join("<td>" + escape(value) + "</td>" for value in cells)
            + "</tr>"
        )
    parts.append(
        '</tbody></table><p class="small">'
        + escape(
            _(
                "Quantities describe recorded amounts, not confirmed consumption. Ratings reflect the observations entered by caregivers."
            )
        )
        + "</p>"
    )
    return "".join(parts)


def food_highlights(summary):
    if not any(summary.get("leaders", {}).values()):
        return ""
    labels = {
        "uses": _("Most frequent food"),
        "rating": _("Highest rated food"),
        "weight": _("Largest recorded weight"),
        "volume": _("Largest recorded volume"),
    }
    parts = ['<div class="feeding-highlights">']
    for metric, names in summary.get("leaders", {}).items():
        if not names:
            continue
        parts.append(
            '<div class="food-highlight"><h3>' + escape(labels[metric]) + "</h3>"
        )
        if len(names) > 1:
            parts.append('<p class="small">' + escape(_("Tied results")) + "</p>")
        for food in [food for food in summary["foods"] if food["name"] in names][:3]:
            if metric == "uses":
                value = _("Recorded meals: %(count)s") % {
                    "count": number_format(food["uses"])
                }
            elif metric == "rating":
                value = _("%(rating)s/5 · Ratings: %(count)s") % {
                    "rating": number_format(food["rating"], 1),
                    "count": number_format(food["rating_count"]),
                }
            else:
                value = quantity(food[metric])
            parts.append(
                "<p><strong>"
                + escape(food["name"])
                + "</strong><br>"
                + escape(value)
                + "</p>"
            )
        if len(names) > 3:
            parts.append(
                '<p class="small">'
                + escape(
                    _("Other tied foods: %(count)s")
                    % {"count": number_format(len(names) - 3)}
                )
                + "</p>"
            )
        parts.append("</div>")
    parts.append("</div>")
    return "".join(parts)
