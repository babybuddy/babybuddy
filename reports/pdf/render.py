"""Localized HTML/vector infographics rendered with Unicode shaping and embedded fonts."""

from datetime import date
from html import escape
from django.utils import translation
from django.utils.formats import date_format, number_format
from django.utils.translation import gettext as _
from .feeding import feeding_html, feeding_metrics
from .care_insights import insights_html
from .duration import duration_label
from .feeding_infographics import feeding_infographics
from .incidents import incident_table

STYLE = """
@page { size: A4; margin: 16mm 17mm; @bottom-right { content: counter(page); color: #51686e; font-size: 8pt; } }
body { font-family: 'DejaVu Sans', 'Noto Sans', 'Noto Sans Hebrew', 'Noto Sans CJK SC', sans-serif; color: #183e47; font-size: 10pt; line-height: 1.55; }
:lang(ja) { font-family: 'Noto Sans CJK JP', sans-serif; }
:lang(ko) { font-family: 'Noto Sans CJK KR', sans-serif; }
:lang(zh-hant), :lang(zh-tw) { font-family: 'Noto Sans CJK TC', sans-serif; }
h1 { font-size: 27pt; line-height: 1.2; margin: 0 0 12pt; }
h2 { font-size: 17pt; margin: 0 0 8pt; line-height: 1.4; }
p { margin: 0 0 9pt; color: #51686e; overflow-wrap: anywhere; }
.hero { background: #eaf3f1; border-radius: 10pt; padding: 16pt; margin: 18pt 0; break-inside: avoid; }
.metric { font-size: 19pt; color: #237f86; font-weight: bold; }
.sleep-clock { break-before: page; break-after: page; } .sleep-clock .note { font-size: 8pt; }
section { margin-top: 20pt; } .summary { break-inside: avoid; break-after: avoid; }
.care-insight { break-inside: avoid; border: 1pt solid #d9e5e2; border-top: 3pt solid #286c59; border-radius: 8pt; padding: 12pt; }
.care-insight h3 { margin-top: 0; }
.care-insight { font-size: 9pt; line-height: 1.3; padding: 10pt; }
.care-insight .small { font-size: 7.5pt; margin-bottom: 4pt; }
.care-insight .feeding-metric { padding: 7pt; }
.care-insight .feeding-metric strong { font-size: 13pt; overflow-wrap: anywhere; }
.care-reference { background: #f2f6f4; border-radius: 6pt; padding: 10pt; margin-bottom: 10pt; }
.care-gauge { height: 20pt; margin: 6pt 0; }
.moment { border-inline-start: 2pt solid #b8d9d4; padding-inline-start: 10pt; break-inside: avoid; }
.chart { direction: ltr; display: flex; align-items: end; height: 110pt; gap: 4pt; margin-top: 8pt; }
.column { flex: 1; text-align: center; font-size: 7pt; color: #183e47; }
.bar { background: #237f86; border-radius: 3pt 3pt 0 0; min-height: 2pt; }
.missing { background: #eaf3f1; } .tick { height: 22pt; padding-top: 3pt; white-space: nowrap; font-size: 6pt; }
.small { font-size: 8pt; } .axis { display: flex; justify-content: space-between; direction: ltr; font-size: 8pt; }
svg { width: 100%; height: 100pt; }
h2, h3 { break-after: avoid; }
.feeding-metrics { display: flex; flex-wrap: wrap; gap: 8pt; margin: 10pt 0; }
.feeding-metric { background: #eaf3f1; border-radius: 6pt; padding: 9pt; width: 28%; break-inside: avoid; }
.feeding-metric span { display: block; font-size: 8pt; color: #51686e; }
.feeding-metric strong { display: block; font-size: 14pt; color: #183e47; }
.feeding-highlights { display: flex; flex-wrap: wrap; gap: 8pt; margin: 12pt 0; }
.food-highlight { width: 44%; border: 1pt solid #d9e5e2; border-radius: 6pt; padding: 8pt; break-inside: avoid; }
.food-highlight h3 { font-size: 10pt; margin: 0 0 6pt; }
.food-highlight p { font-size: 8pt; margin-bottom: 4pt; }
.food-table { border-collapse: collapse; width: 100%; table-layout: fixed; font-size: 8pt; margin: 8pt 0; }
.food-table thead { display: table-header-group; }
.food-table th { text-align: start; background: #eaf3f1; color: #183e47; }
.food-table th, .food-table td { padding: 7pt 5pt; border-bottom: 1pt solid #d9e5e2; overflow-wrap: anywhere; }
.food-table tr { break-inside: avoid; }
.food-table th:first-child { width: 23%; }
.food-table th:nth-child(2) { width: 12%; }
.feeding-comparison { border: 1pt solid #d9e5e2; border-radius: 8pt; padding: 12pt; break-inside: avoid; }
.feeding-comparison h2 { font-size: 15pt; }
.feeding-comparison h3 { font-size: 11pt; margin: 12pt 0 8pt; }
.feeding-comparison .metric { font-size: 14pt; }
.feeding-bar-label { display: flex; justify-content: space-between; gap: 10pt; font-size: 10pt; }
.feeding-bar-label strong { max-width: 70%; overflow-wrap: anywhere; }
.feeding-bar-label span { white-space: nowrap; }
.feeding-track { height: 8pt; background: #eaf3f1; border-radius: 4pt; margin: 4pt 0 9pt; }
.feeding-fill { height: 8pt; background: #237f86; border-radius: 4pt; }
.feeding-comparison .small { margin: 8pt 0 0; }
.incident-table { width: 100%; table-layout: fixed; border-collapse: collapse; font-size: 8.5pt; margin: 10pt 0; }
.incident-table thead { display: table-header-group; }
.incident-table th { text-align: start; background: #eaf3f1; }
.incident-table th, .incident-table td { padding: 8pt 6pt; border-bottom: 1pt solid #d9e5e2; vertical-align: top; overflow-wrap: anywhere; }
.incident-table th:first-child { width: 19%; }
.incident-table th:nth-child(2) { width: 24%; }
.incident-table th:nth-child(3) { width: 16%; }
.incident-table td:last-child { white-space: pre-wrap; }
.incident-table tr { break-inside: avoid; }
.incident-time { display: block; color: #51686e; font-size: 8pt; }
"""


def paragraph(text, css=""):
    return f'<p class="{css}">{escape(str(text))}</p>'


def date_label(value):
    return date_format(date.fromisoformat(value), "SHORT_DATE_FORMAT")


def bars(buckets):
    maximum = max((b["count"] or 0 for b in buckets), default=1) or 1
    width = 490 / len(buckets)
    shapes = []
    for index, bucket in enumerate(buckets):
        count = bucket["count"]
        height = 70 * count / maximum if count is not None else 2
        label = number_format(count) if count is not None else "-"
        tick = (
            date_label(bucket["start"])
            if len(buckets) <= 7 or index in (0, len(buckets) // 2, len(buckets) - 1)
            else ""
        )
        x = index * width
        color = "#237f86" if count is not None else "#eaf3f1"
        shapes.append(
            f'<rect x="{x+2:.2f}" y="{90-height:.2f}" width="{width-4:.2f}" height="{height:.2f}" fill="{color}" rx="2"/><text x="{x+width/2:.2f}" y="{86-height:.2f}" font-size="7" text-anchor="middle">{escape(label)}</text><text x="{x+width/2:.2f}" y="102" font-size="6" text-anchor="middle">{escape(tick)}</text>'
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 490 110" direction="ltr">'
        + "".join(shapes)
        + "</svg>"
    )


def measurements(points, references=()):
    days = [date.fromisoformat(p["day"]).toordinal() for p in points]
    values = [p["measurement"] for p in points]
    all_days = days + [
        date.fromisoformat(x).toordinal() for trace in references for x in trace["x"]
    ]
    all_values = values + [y for trace in references for y in trace["y"]]
    low, high = min(all_values), max(all_values)
    first, last = min(all_days), max(all_days)

    def position(day, value):
        return 35 + 410 * (day - first) / max(1, last - first), 125 - 100 * (
            value - low
        ) / (high - low or 1)

    shapes = []
    for trace in references:
        coordinates = [
            position(date.fromisoformat(x).toordinal(), y)
            for x, y in zip(trace["x"], trace["y"])
        ]
        path = " ".join(f"{x:.2f},{y:.2f}" for x, y in coordinates)
        shapes.append(
            f'<polyline points="{path}" fill="none" stroke="#71838a" stroke-dasharray="3 3" stroke-width="1"/>'
        )
        shapes.append(
            f'<text x="450" y="{coordinates[-1][1]+2:.2f}" font-size="8">{escape(trace["name"])}</text>'
        )
    for day, value in zip(days, values):
        x, y = position(day, value)
        shapes.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="#237f86"/>')
    for value in (low, (low + high) / 2, high):
        _x, y = position(first, value)
        shapes.append(
            f'<text x="30" y="{y+2:.2f}" text-anchor="end" font-size="7">{escape(number_format(value,1))}</text>'
        )
    return (
        paragraph(points[0]["measurement_unit"], "small")
        + '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 490 150" style="height:155pt" direction="ltr"><path d="M 35 15 V 130 H 445" fill="none" stroke="#b8d9d4"/>'
        + "".join(shapes)
        + '</svg><div class="axis"><span>'
        + escape(date_label(date.fromordinal(first).isoformat()))
        + "</span><span>"
        + escape(date_label(date.fromordinal(last).isoformat()))
        + "</span></div>"
    )


def report_html(snapshot, summary):
    language = translation.get_language()
    direction = "rtl" if translation.get_language_bidi() else "ltr"
    start = date_format(date.fromisoformat(snapshot["start"]), "DATE_FORMAT")
    end = date_format(date.fromisoformat(snapshot["end"]), "DATE_FORMAT")
    parts = [
        f'<!doctype html><html lang="{escape(language, quote=True)}" dir="{direction}"><head><meta charset="utf-8"><title>{escape(_("A story of care"))}</title><style>{STYLE}</style></head><body>',
        f'<h1>{escape(_("A story of care"))}</h1><h2>{escape(snapshot["child"])}</h2>',
        paragraph(_("%(start)s to %(end)s") % {"start": start, "end": end}),
        '<div class="hero"><h2>' + escape(_("The period at a glance")) + "</h2>",
        paragraph(
            _("Recorded events: %(count)s")
            % {"count": number_format(summary["count"])},
            "metric",
        ),
        paragraph(
            _("Records cover %(active)s of %(days)s days in this period.")
            % {
                "active": number_format(summary["active_days"]),
                "days": number_format(snapshot["days"]),
            }
        ),
        paragraph(
            _(
                "This story reflects recorded care. Days without records do not mean care did not happen. Only topics with usable data are included."
            )
        ),
        "</div>",
    ]
    parts.append(feeding_metrics(snapshot.get("feeding_summary")))
    parts.append(feeding_infographics(snapshot.get("feeding_summary")))
    from .sleep_clock import clock_html

    parts.append(clock_html(snapshot.get("sleep_pattern"), "#237f86"))
    parts.append(insights_html(snapshot.get("insights", [])))
    for section in summary["sections"]:
        parts.extend(
            [
                '<section><div class="summary"><h2>'
                + escape(
                    _("BMI" if section["kind"] == "Estimated BMI" else section["kind"])
                )
                + "</h2>",
                paragraph(
                    _("Records: %(count)s. Days with records: %(days)s.")
                    % {
                        "count": number_format(section["count"]),
                        "days": number_format(section["active_days"]),
                    }
                ),
            ]
        )
        for unit, value in section["totals"].items():
            parts.append(
                paragraph(
                    _("Recorded duration: %(duration)s.")
                    % {"duration": duration_label(value * 3600)},
                    "metric",
                )
            )
        points = section["measurements"]
        if len(points) >= 2 and section["active_days"] >= 2:
            parts.append(
                paragraph(
                    _("Recorded values changed from %(first)s to %(last)s %(unit)s.")
                    % {
                        "first": number_format(points[0]["measurement"], 2),
                        "last": number_format(points[-1]["measurement"], 2),
                        "unit": points[0]["measurement_unit"],
                    }
                )
            )
        if points:
            references = snapshot.get("growth", {}).get(section["kind"], [])
            parts.append(measurements(points, references))
            if references:
                parts.append(
                    paragraph(
                        _("WHO reference curves") + ": P3, P15, P50, P85, P97", "small"
                    )
                )
                parts.append(
                    paragraph(
                        (
                            _("WHO reference: girls, from the child profile.")
                            if snapshot.get("reference_sex") == "girl"
                            else _("WHO reference: boys, from the child profile.")
                        ),
                        "small",
                    )
                )
                if snapshot.get("corrected_age"):
                    parts.append(
                        paragraph(_("Percentiles plotted by corrected age"), "small")
                    )
            elif section["kind"] in snapshot.get("growth", {}) and snapshot.get(
                "reference_sex"
            ) not in ("boy", "girl"):
                parts.append(
                    paragraph(
                        _(
                            "Choose boy or girl in the child profile to show WHO reference curves."
                        ),
                        "small",
                    )
                )
        elif (
            section["kind"] != "Incidents"
            and not points
            and section["count"] >= 2
            and section["active_days"] >= 2
        ):
            parts.extend(
                [
                    bars(section["buckets"]),
                    paragraph(
                        _(
                            "Recorded events by day or week. A dash means no records in that interval."
                        ),
                        "small",
                    ),
                ]
            )
        if section["totals"]:
            parts.append(
                paragraph(
                    _(
                        "Durations include records started in this period and are clipped at its end."
                    ),
                    "small",
                )
            )
        if section["kind"] == "Estimated BMI":
            parts.append(
                paragraph(
                    _(
                        "Calculated from weight and height measured up to five days apart. No clinical classification."
                    ),
                    "small",
                )
            )
        if section["kind"] == "Developmental milestones":
            parts.append(
                paragraph(
                    _(
                        "Reference periods guide observation and do not diagnose developmental delay."
                    ),
                    "small",
                )
            )
        if section["kind"] == "Activities and discoveries":
            parts.append(
                paragraph(
                    _(
                        "Activity records describe opportunities to play and explore, not developmental milestones."
                    ),
                    "small",
                )
            )
        parts.append("</div>")
        if section["kind"] == "Feeding":
            parts.append(feeding_html(snapshot.get("feeding_summary")))
        if section["kind"] == "Incidents":
            parts.append(incident_table(section["highlights"]))
        elif section["highlights"]:
            parts.append(
                paragraph(
                    _("Achieved milestones")
                    if section["kind"] == "Developmental milestones"
                    else _("Recent recorded moments")
                )
            )
            for item in section["highlights"]:
                parts.append(
                    paragraph(f'{date_label(item["day"])} · {item["detail"]}', "moment")
                )
        parts.append("</section>")
    parts.append("</body></html>")
    return "".join(parts)


def deny_external_resource(url, *args, **kwargs):
    """The document is self-contained; never fetch URLs from report content."""
    raise ValueError("External PDF resources are disabled.")


def render_pdf(snapshot, summary, theme="current"):
    from weasyprint import HTML
    from .options import validate_theme
    from .gentle import report_html as gentle_html

    validate_theme(theme)
    return HTML(
        string=(
            report_html(snapshot, summary)
            if theme == "current"
            else gentle_html(snapshot, summary, theme)
        ),
        url_fetcher=deny_external_resource,
    ).write_pdf()
