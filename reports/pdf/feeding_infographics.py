"""Printable feeding comparisons, with explicit categories and units."""

from html import escape
from django.utils.formats import number_format
from django.utils.translation import gettext as _, ngettext
from .duration import duration_label
from .feeding import quantity


def bar(value, maximum):
    width = 100 * value / maximum if maximum else 0
    return (
        '<div class="feeding-track" aria-hidden="true">'
        f'<div class="feeding-fill" style="width:{width:.2f}%"></div></div>'
    )


def breastfeeding_html(sides):
    if not any(side["count"] or side["seconds"] for side in sides.values()):
        return ""
    left, right, both = (
        sides[key] for key in ("left breast", "right breast", "both breasts")
    )
    uses = [left["count"] + both["count"], right["count"] + both["count"]]
    labels = [_("Left breast"), _("Right breast")]
    parts = [
        '<section class="feeding-comparison"><h2>'
        + escape(_("Breastfeeding by side"))
        + "</h2>"
    ]
    if max(uses):
        leader = (
            _("Tied results") if uses[0] == uses[1] else labels[uses.index(max(uses))]
        )
        parts.append(
            '<p class="metric">'
            + escape(_("Most used breast: %(side)s") % {"side": leader})
            + "</p>"
        )
        for label, count in zip(labels, uses):
            detail = ngettext("%(count)s session", "%(count)s sessions", count) % {
                "count": number_format(count)
            }
            parts.append(
                '<div class="feeding-bar-label"><strong>'
                + escape(label)
                + "</strong><span>"
                + escape(detail)
                + "</span></div>"
                + bar(count, max(uses))
            )
        parts.append(
            '<p class="small">'
            + escape(
                _(
                    "Counts include sessions started in this period. Sessions using both breasts count once for each side."
                )
            )
            + "</p>"
        )
    parts.append("<h3>" + escape(_("Recorded time by side")) + "</h3>")
    maximum = max(side["seconds"] for side in sides.values())
    for label, side in zip(
        [_("Left breast only"), _("Right breast only"), _("Both breasts")],
        [left, right, both],
    ):
        value = (
            duration_label(side["seconds"])
            if side["count"] or side["seconds"]
            else _("Not recorded")
        )
        parts.append(
            '<div class="feeding-bar-label"><strong>'
            + escape(label)
            + "</strong><span>"
            + escape(value)
            + "</span></div>"
            + bar(side["seconds"], maximum)
        )
    parts.append(
        '<p class="small">'
        + escape(
            _(
                "Time is limited to the selected period. Sessions using both breasts have no separate time per side; their duration is shown separately. Duration does not measure milk intake."
            )
        )
        + "</p></section>"
    )
    return "".join(parts)


def feeding_infographics(summary):
    breakdown = (summary or {}).get("breakdown")
    if not breakdown:
        return ""
    parts = [breastfeeding_html(breakdown["sides"])]
    labels = {
        "breast milk": _("Breast milk"),
        "formula": _("Formula"),
        "fortified breast milk": _("Fortified breast milk"),
        "solid food": _("Food"),
    }
    for kind, title in [
        ("volume", _("Feeding volume by type")),
        ("weight", _("Feeding weight by type")),
    ]:
        items = [item for item in breakdown["amounts"] if item[kind] is not None]
        if not items:
            continue
        maximum = max(item[kind]["value"] for item in items)
        parts.append(
            '<section class="feeding-comparison"><h2>' + escape(title) + "</h2>"
        )
        for item in items:
            parts.append(
                '<div class="feeding-bar-label"><strong>'
                + escape(labels.get(item["type"], item["type"]))
                + "</strong><span>"
                + escape(quantity(item[kind]))
                + "</span></div>"
                + bar(item[kind]["value"], maximum)
            )
        parts.append(
            '<p class="small">'
            + escape(
                _(
                    "Quantities describe recorded amounts, not confirmed consumption. Breastfeeding time is not converted to volume."
                )
            )
            + "</p></section>"
        )
    return "".join(parts)
