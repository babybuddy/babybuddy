"""An accessible, localized 24-hour illustration of descriptive sleep means."""

from datetime import date, time
from html import escape
from math import cos, pi, sin
from django.utils.formats import date_format, number_format, time_format
from django.utils.translation import gettext as _
from .duration import duration_label


def clock_label(seconds):
    minutes = int(seconds / 60 + 0.5) % 1440
    return time_format(time(minutes // 60, minutes % 60), "H:i")


def position(seconds, radius):
    angle = seconds / 86400 * 2 * pi - pi / 2
    return 160 + radius * cos(angle), 160 + radius * sin(angle)


def clock_html(pattern, accent="#648da9"):
    if not pattern:
        return ""
    shapes = [
        '<path d="M44 160 A116 116 0 0 1 276 160 Z" fill="#e9edf6"/>',
        '<path d="M44 160 A116 116 0 0 0 276 160 Z" fill="#fff1cd"/>',
        '<path d="M165 103a18 18 0 1 0 12 25a15 15 0 0 1-12-25" fill="#7785a6"/>',
        '<circle cx="160" cy="207" r="13" fill="#d5a249"/>',
        '<path d="M160 185v-6m0 56v-6m-22-22h-6m56 0h-6m-37-15-4-4m38 38-4-4m-30 0-4 4m38-38-4 4" stroke="#d5a249" stroke-width="2" stroke-linecap="round"/>',
        '<circle cx="160" cy="160" r="116" fill="none" stroke="#d6dce0" stroke-width="1"/>',
    ]
    for hour in range(24):
        x, y = position(hour * 3600, 140)
        shapes.append(
            f'<text x="{x:.2f}" y="{y+4:.2f}" text-anchor="middle" font-size="11" fill="#485761">{escape(number_format(hour))}</text>'
        )
    cards = []
    for key, radius, color, label in (
        ("night", 104, accent, _("Night sleep · outer arc")),
        ("day", 80, "#96733b", _("Daytime sleep · inner arc")),
    ):
        group = pattern["groups"][key]
        start, end = group["start"], group["end"]
        if start is not None and end is not None:
            span = (end - start) % 86400
            points = [
                position((start + span * index / 64) % 86400, radius)
                for index in range(65)
            ]
            path = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
            shapes.append(
                f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="10" stroke-linecap="round"/>'
            )
            for seconds in (start, end):
                x, y = position(seconds, radius)
                shapes.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="white" stroke="{color}" stroke-width="2"/>'
                )
            timing = _("Average start: %(start)s · average end: %(end)s") % {
                "start": clock_label(start),
                "end": clock_label(end),
            }
        else:
            timing = (
                _("Not enough records for an average.")
                if group["count"] < 2
                else _("The recorded times do not have a defined circular mean.")
            )
        duration = (
            _("Average session duration: %(duration)s")
            % {"duration": duration_label(group["duration"])}
            if group["duration"] is not None
            else ""
        )
        coverage = _("Sessions: %(count)s · days with records: %(days)s") % {
            "count": number_format(group["count"]),
            "days": number_format(group["days"]),
        }
        cards.append(
            f'<div class="sleep-clock-card"><h3>{escape(label)}</h3><p>{escape(timing)}</p><p>{escape(duration)}</p><p class="note">{escape(coverage)}</p></div>'
        )
    window = _(
        "Last 90 days: %(start)s to %(end)s, independently of the report period."
    ) % {
        key: date_format(date.fromisoformat(pattern[key]), "SHORT_DATE_FORMAT")
        for key in ("start", "end")
    }
    caption = _(
        "Day: 06:00–18:00. Night: 18:00–06:00. Each session is grouped by its local start time. Arcs join average start and end times; they do not show continuous sleep or a clinical target."
    )
    excluded = _(
        "Open or incomplete-at-cutoff sessions excluded from the averages: %(count)s."
    ) % {"count": number_format(pattern["excluded"])}
    title = _("A little clock of sleep")
    return (
        '<section class="sleep-clock"><h2>'
        + escape(title)
        + '</h2><p class="note">'
        + escape(window)
        + '</p><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 320" style="width:250pt;height:250pt;display:block;margin:auto" role="img" aria-label="'
        + escape(title, quote=True)
        + '">'
        + "".join(shapes)
        + "</svg>"
        + "".join(cards)
        + '<p class="note">'
        + escape(caption)
        + '</p><p class="note">'
        + escape(excluded)
        + "</p></section>"
    )
