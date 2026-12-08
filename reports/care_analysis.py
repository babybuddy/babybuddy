"""Descriptive historical comparisons, independent of persistence and UI."""

from datetime import date, timedelta
from math import isfinite


def growth_change(points):
    """Compare the last two distinct dates; project their daily change 30 days."""
    by_day = {}
    for at, value in sorted(points, key=lambda point: point[0]):
        if isfinite(value) and value > 0:
            by_day[date.fromisoformat(at[:10])] = value
    days = sorted(by_day)
    if len(days) < 2:
        return None
    previous, latest = days[-2:]
    before, after = by_day[previous], by_day[latest]
    delta = after - before
    elapsed = (latest - previous).days
    projected = after + delta / elapsed * 30
    return dict(
        previous=previous.isoformat(),
        latest=latest.isoformat(),
        before=before,
        after=after,
        delta=delta,
        days=elapsed,
        percent=100 * delta / before,
        daily=delta / elapsed,
        projected=projected if isfinite(projected) and projected > 0 else None,
        projected_on=(latest + timedelta(days=30)).isoformat(),
    )


def estimate_on(analysis, on):
    """Extrapolate the recorded trend to a date without creating a measurement."""
    if analysis is None:
        return None
    latest = date.fromisoformat(analysis["latest"])
    if on < latest:
        return None
    value = analysis["after"] + analysis["daily"] * (on - latest).days
    return value if isfinite(value) and value > 0 else None


def quartile(values, fraction):
    """Linearly interpolate an inclusive quantile of a nonempty sorted sample."""
    position = (len(values) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(values) - 1)
    return values[lower] + (values[upper] - values[lower]) * (position - lower)


def feeding_comparison(durations):
    """Compare the latest feed with its prior-week sample, excluding Tukey outliers.

    The caller selects the time window. Never filter the latest observation.
    Require four previous sessions and a positive IQR before filtering.
    """
    valid = [value for value in durations if isfinite(value) and value > 0]
    if not valid:
        return None
    latest, *previous = valid
    previous.sort()
    total = len(previous)
    if total >= 4:
        lower, upper = quartile(previous, 0.25), quartile(previous, 0.75)
        spread = upper - lower
        if spread > 0:
            previous = [
                value
                for value in previous
                if lower - 1.5 * spread <= value <= upper + 1.5 * spread
            ]
    return dict(
        seconds=latest,
        count=len(previous),
        excluded_count=total - len(previous),
        sample_total=total,
        median=quartile(previous, 0.5) if previous else None,
        q1=quartile(previous, 0.25) if previous else None,
        q3=quartile(previous, 0.75) if previous else None,
        percentile=(
            (
                100
                * (
                    sum(v < latest for v in previous)
                    + sum(v == latest for v in previous) / 2
                )
                / len(previous)
            )
            if previous
            else None
        ),
        minimum=min(previous) if previous else None,
        maximum=max(previous) if previous else None,
    )


def band_position(value, lower, upper):
    """Place reference bounds at 20% and 80%, clamping outlying observations."""
    return max(0, min(100, 20 + 60 * (value - lower) / (upper - lower)))
