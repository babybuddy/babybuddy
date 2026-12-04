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


def feeding_comparison(durations):
    """Input is newest first; compare the latest with up to 15 earlier feeds."""
    valid = [value for value in durations if isfinite(value) and value > 0][:16]
    if not valid:
        return None
    latest, *previous = valid
    return dict(
        seconds=latest,
        count=len(previous),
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
