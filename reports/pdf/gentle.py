"""Localized illustrated reports built from authorized immutable snapshots."""

from collections import Counter
from datetime import date, datetime
from pathlib import Path
from django.template.loader import render_to_string
from django.utils import translation, timezone
from django.utils.formats import date_format, number_format
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _
from .duration import duration_label
from .feeding import quantity
from .incidents import incident_table
from .options import validate_theme
from .sleep_clock import clock_html

PALETTES = {
    "blue": {
        "ink": "#304b61",
        "muted": "#586b79",
        "accent": "#648da9",
        "wash": "#eaf2f6",
        "line": "#ccdae3",
    },
    "pink": {
        "ink": "#624754",
        "muted": "#78616b",
        "accent": "#b57c91",
        "wash": "#f7eaf0",
        "line": "#e6ced7",
    },
}
SOURCES = {
    "Weight": "https://www.who.int/tools/child-growth-standards/standards/weight-for-age",
    "Height": "https://www.who.int/tools/child-growth-standards/standards/length-height-for-age",
    "Head Circumference": "https://www.who.int/tools/child-growth-standards/standards/head-circumference-for-age",
    "Estimated BMI": "https://www.who.int/toolkits/child-growth-standards/standards/body-mass-index-for-age-bmi-for-age",
}


def artwork(name, palette):
    path = Path(__file__).resolve().parent / "assets" / f"{name}.svg"
    return mark_safe(
        path.read_text()
        .replace("__WASH__", palette["wash"])
        .replace("__ACCENT__", palette["accent"])
    )


def day_label(value):
    return date_format(date.fromisoformat(value), "SHORT_DATE_FORMAT")


def moment_label(value):
    return date_format(
        timezone.localtime(datetime.fromisoformat(value)), "DATETIME_FORMAT"
    )


def side_cards(summary):
    sides = summary.get("breakdown", {}).get("sides", {})
    both = sides.get("both breasts", {"count": 0, "seconds": 0})
    cards = []
    for key, label in (
        ("left breast", _("Left breast")),
        ("right breast", _("Right breast")),
    ):
        side = sides.get(key, {"count": 0, "seconds": 0})
        cards.append(
            dict(
                label=label,
                count=number_format(side["count"] + both["count"]),
                duration=duration_label(side["seconds"]),
            )
        )
    return cards, _(
        "Both breasts: %(count)s sessions, %(duration)s recorded together."
    ) % {
        "count": number_format(both["count"]),
        "duration": duration_label(both["seconds"]),
    }


def diaper_cards(rows):
    counts = Counter((bool(r["wet"]), bool(r["solid"])) for r in rows)
    labels = [
        ((True, False), _("Wet only")),
        ((False, True), _("Solid only")),
        ((True, True), _("Wet and solid")),
        ((False, False), _("Neither marked")),
    ]
    return [
        dict(label=label, count=number_format(counts[key])) for key, label in labels
    ]


def medication_cards(rows):
    groups = {}
    for row in rows:
        group = groups.setdefault(
            row["treatment_id"], dict(name=row["title"], given=0, skipped=0, pending=0)
        )
        group[row["status"]] += 1
    return [
        dict(
            name=g["name"],
            given=number_format(g["given"]),
            skipped=number_format(g["skipped"]),
            pending=number_format(g["pending"]),
        )
        for g in groups.values()
    ]


def skin_summary(rows):
    counts = Counter(row.get("rash_severity", "") for row in rows)
    return _(
        "Diaper rash markings: mild %(mild)s, moderate %(moderate)s, severe %(severe)s, unspecified %(unknown)s. Cream marked as used in %(cream)s changes."
    ) % {
        "mild": number_format(counts["mild"]),
        "moderate": number_format(counts["moderate"]),
        "severe": number_format(counts["severe"]),
        "unknown": number_format(counts[""]),
        "cream": number_format(sum(row.get("rash_cream") is True for row in rows)),
    }


def report_html(snapshot, summary, theme):
    from .render import measurements

    validate_theme(theme)
    palette = PALETTES[theme]
    feeding = snapshot.get("feeding_summary", {})
    story = snapshot.get("story", {})
    sides, bilateral = side_cards(feeding)
    doses = story.get("doses", [])
    sections = []
    source_sections = list(summary["sections"])
    if doses and not any(s["kind"] == "Medication" for s in source_sections):
        source_sections.append(
            dict(
                kind="Medication",
                count=0,
                active_days=0,
                totals={},
                measurements=[],
                highlights=[],
            )
        )
    for section in source_sections:
        kind = section["kind"]
        points = section["measurements"]
        references = snapshot.get("growth", {}).get(kind, [])
        chart = measurements(points, references) if points else ""
        chart = chart.replace("#237f86", palette["accent"]).replace(
            "#b8d9d4", palette["line"]
        )
        items = [
            dict(day=day_label(r["day"]), detail=r["detail"])
            for r in section["highlights"]
        ]
        section_data = dict(
            kind=kind,
            title=_("BMI" if kind == "Estimated BMI" else kind),
            count=number_format(section["count"]),
            coverage=_("Records: %(count)s. Days with records: %(days)s.")
            % {
                "count": number_format(section["count"]),
                "days": number_format(section["active_days"]),
            },
            duration=(
                duration_label(section["totals"].get("h", 0) * 3600)
                if section["totals"]
                else ""
            ),
            chart=mark_safe(chart),
            references=references,
            source=SOURCES.get(kind),
            items=items,
            latest=(
                f'{number_format(points[-1]["measurement"], 2)} {points[-1]["measurement_unit"]} · {day_label(points[-1]["day"])}'
                if points
                else ""
            ),
            incidents=(
                mark_safe(incident_table(section["highlights"]))
                if kind == "Incidents"
                else ""
            ),
        )
        sections.append(section_data)
    order = [
        "Feeding",
        "Sleep",
        "Weight",
        "Height",
        "Head Circumference",
        "Estimated BMI",
        "Developmental milestones",
        "Activities and discoveries",
        "Tummy Time",
        "Diaper Changes",
        "Baths",
        "Temperature",
        "Incidents",
        "Medication",
        "Pumping",
        "Notes",
    ]
    sections.sort(key=lambda s: order.index(s["kind"]))
    amounts = [
        dict(
            label=_(row["type"]),
            volume=quantity(row["volume"]),
            weight=quantity(row["weight"]),
        )
        for row in feeding.get("breakdown", {}).get("amounts", [])
    ]
    foods = [
        dict(
            name=row["name"],
            uses=number_format(row["uses"]),
            volume=quantity(row["volume"]),
            weight=quantity(row["weight"]),
        )
        for row in feeding.get("foods", [])
    ]
    pumping = story.get("pumping", [])
    known = [r["amount"] for r in pumping if r["amount_unit"] == "ml"]
    context = dict(
        snapshot=snapshot,
        palette=palette,
        sections=sections,
        language=translation.get_language(),
        direction="rtl" if translation.get_language_bidi() else "ltr",
        period=_("%(start)s to %(end)s")
        % {"start": day_label(snapshot["start"]), "end": day_label(snapshot["end"])},
        coverage=_("Records cover %(active)s of %(days)s days in this period.")
        % {
            "active": number_format(summary["active_days"]),
            "days": number_format(snapshot["days"]),
        },
        bear=artwork("bear", palette),
        baby=artwork("baby", palette),
        moon=artwork("moon", palette),
        sleep_clock=mark_safe(
            clock_html(snapshot.get("sleep_pattern"), palette["accent"])
        ),
        sides=sides,
        bilateral=bilateral,
        feeding=feeding,
        amounts=amounts,
        foods=foods,
        diapers=diaper_cards(story.get("diapers", [])),
        diaper_details=bool(story.get("diapers")),
        skin=skin_summary(story.get("diapers", [])),
        medications=medication_cards(doses),
        skipped=[
            dict(name=r["title"], at=moment_label(r["at"]), detail=r["detail"])
            for r in doses
            if r["status"] == "skipped"
        ],
        pumping_amount=f"{number_format(sum(known), 2)} mL" if known else "",
        pumping_unknown=any(r["amount_unit"] != "ml" for r in pumping),
        events=[
            dict(name=r["title"], at=moment_label(r["at"]), detail=r["detail"])
            for r in story.get("events", [])
        ],
    )
    return render_to_string("reports/pdf/gentle.html", context)
