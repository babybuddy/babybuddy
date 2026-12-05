"""Unit conversion and windowed BMI rules, independent of persistence and HTTP."""

from datetime import datetime, time, timedelta
from math import isfinite

WEIGHT_FACTORS = {"kg": 1, "g": 0.001, "lb": 0.45359237}
LENGTH_FACTORS = {"cm": 1, "in": 2.54}


def normalized(value, unit, *, weight=False):
    factor = (WEIGHT_FACTORS if weight else LENGTH_FACTORS).get(unit)
    if factor is None or not isfinite(value) or value <= 0:
        return None
    return value * factor


def measurement_date(record):
    measured_time = getattr(record, "measured_time", None)
    return (
        datetime.combine(record.date, measured_time).isoformat()
        if measured_time is not None
        else record.date.isoformat()
    )


BMI_WINDOW_DAYS = 5


def _measurement_index(records, field, *, weight=False):
    """Keep the latest valid measurement per child and calendar date."""
    index = {}
    for record in sorted(
        records,
        key=lambda row: (
            row.date,
            getattr(row, "measured_time", None) or time.min,
            row.pk,
        ),
    ):
        value = normalized(getattr(record, field), record.unit, weight=weight)
        if value is not None:
            index[(getattr(record, "child_id", None), record.date)] = (record, value)
    return index


def _nearest(index, child_id, day):
    """Prefer the same day, then the nearest day, breaking ties toward the past."""
    offsets = [0]
    for distance in range(1, BMI_WINDOW_DAYS + 1):
        offsets.extend((-distance, distance))
    for offset in offsets:
        match = index.get((child_id, day + timedelta(days=offset)))
        if match is not None:
            return match
    return None


def bmi_observations(weights, heights):
    """Derive BMI on measurement dates using same-child values within five days.

    Preserve every valid weight. On dates without a valid weight, emit one
    estimate for the latest valid height, using the nearest valid weight.
    Nothing is persisted; editing source measurements changes the projection.
    """
    weights, heights = list(weights), list(heights)
    weight_index = _measurement_index(weights, "weight", weight=True)
    height_index = _measurement_index(heights, "height")
    result = []
    for weight in sorted(
        weights, key=lambda item: (item.date, item.measured_time or time.min, item.pk)
    ):
        value = normalized(weight.weight, weight.unit, weight=True)
        match = _nearest(height_index, getattr(weight, "child_id", None), weight.date)
        if value is not None and match is not None:
            result.append(_bmi_observation(weight, value, match[0], match[1], weight))
    for key, (height, value) in height_index.items():
        if key in weight_index:
            continue
        match = _nearest(weight_index, *key)
        if match is not None:
            result.append(_bmi_observation(match[0], match[1], height, value, height))
    return sorted(result, key=lambda item: item["at"])


def _bmi_observation(weight, kilograms, height, centimeters, anchor):
    return dict(
        at=measurement_date(anchor),
        value=round(kilograms / (centimeters / 100) ** 2, 2),
        weight=kilograms,
        height=centimeters,
        weight_at=measurement_date(weight),
        height_at=measurement_date(height),
        days_apart=abs((weight.date - height.date).days),
    )


def calculated_bmi(weights, heights):
    """Preserve the chart contract while sharing source-aware BMI calculations."""
    return [(row["at"], row["value"]) for row in bmi_observations(weights, heights)]
