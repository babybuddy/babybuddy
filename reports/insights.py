"""Presentation of growth measurements and care events as chart data."""

from collections import defaultdict
from datetime import datetime, timedelta, time, timezone as dt_timezone
from django.utils import timezone, formats
from django.utils.translation import gettext as _
from core.measurement_units import convert, LABELS
from .measurements import normalized, measurement_date, calculated_bmi


def figure(data, title, unit):
    return {
        "data": data,
        "layout": {
            "title": {"text": title},
            "xaxis": {"title": {"text": _("Date")}},
            "yaxis": {"title": {"text": unit}},
        },
    }


def series(name, points, **extra):
    return {
        "type": "scatter",
        "name": name,
        "x": [p[0] for p in points],
        "y": [p[1] for p in points],
        **extra,
    }


def growth(records, field, label, child, references, unit=None):
    canonical = "kg" if field == "weight" else "cm"
    unit = unit or canonical
    quantity = "weight" if field == "weight" else "length"
    points, unknown = [], []
    for record in sorted(records, key=lambda item: (measurement_date(item), item.pk)):
        raw = getattr(record, field)
        value = normalized(raw, record.unit, weight=field == "weight")
        if value is None:
            unknown.append(
                {
                    "date": measurement_date(record),
                    "value": raw,
                    "unit": record.unit or _("Unit not specified"),
                }
            )
        else:
            points.append(
                (measurement_date(record), convert(value, canonical, unit, quantity))
            )
    data = [series(f"{label} ({unit})", points)] if points else []
    corrected = child.due_date and child.due_date > child.birth_date
    anchor = child.due_date if corrected else child.birth_date
    if points and references:
        last = max(item.date for item in records)
        visible = [
            row for row in references if anchor + timedelta(days=row["age"]) <= last
        ]
        for percentile in ("P3", "P15", "P50", "P85", "P97"):
            data.append(
                series(
                    percentile,
                    [
                        (
                            (anchor + timedelta(days=row["age"])).isoformat(),
                            convert(row[percentile], canonical, unit, quantity),
                        )
                        for row in visible
                    ],
                    mode="lines",
                    hovertemplate=f"%{{x}}<br>%{{y}} {unit}<extra>{percentile}</extra>",
                )
            )
    title = str(label)
    if corrected and references:
        title += " — " + _("Percentiles plotted by corrected age")
    result = figure(data, title, f"{label} ({unit})")
    result["unconverted"] = unknown
    return result


def bmi(records, weights, heights):
    manual = [
        (item.date.isoformat(), item.bmi)
        for item in sorted(records, key=lambda item: (item.date, item.pk))
    ]
    calculated = calculated_bmi(weights, heights)
    data = []
    if manual:
        data.append(series(_("Recorded BMI"), manual))
    if calculated:
        data.append(series(_("BMI"), calculated))
    return figure(data, _("Body Mass Index (BMI)"), "kg/m²")


def pumping_duration(records):
    totals = defaultdict(float)
    for record in records:
        cursor = timezone.localtime(record.start)
        end = record.end.astimezone(dt_timezone.utc)
        while cursor.astimezone(dt_timezone.utc) < end:
            midnight = datetime.combine(
                cursor.date() + timedelta(days=1), time.min, tzinfo=cursor.tzinfo
            )
            stop = min(midnight.astimezone(dt_timezone.utc), end)
            totals[cursor.date()] += (
                stop - cursor.astimezone(dt_timezone.utc)
            ).total_seconds() / 60
            cursor = stop.astimezone(cursor.tzinfo)
    return figure(
        (
            [
                series(
                    _("Pumping duration"),
                    [
                        (day.isoformat(), round(value, 2))
                        for day, value in sorted(totals.items())
                    ],
                    type="bar",
                )
            ]
            if totals
            else []
        ),
        _("Daily pumping duration"),
        _("Minutes"),
    )


def feeding_occurrences(records):
    from reports.feeding_units import feeding_amounts

    return feeding_amounts(records, occurrence=True)


def temperature(records, unit="C"):
    points, unknown = [], []
    for record in sorted(records, key=lambda row: (row.time, row.pk)):
        at = timezone.localtime(record.time).replace(tzinfo=None).isoformat()
        if record.unit:
            points.append(
                (at, convert(record.temperature, record.unit, unit, "temperature"))
            )
        else:
            unknown.append(
                {
                    "date": at,
                    "value": record.temperature,
                    "unit": _("Unit not specified"),
                }
            )
    label = f'{_("Temperature")} ({LABELS[unit]})'
    result = figure([series(label, points)] if points else [], _("Temperature"), label)
    result["unconverted"] = unknown
    return result
