"""Descriptive circular sleep timing, without persistence or clinical thresholds."""

from math import atan2, cos, hypot, pi, sin


def circular_seconds(values):
    if len(values) < 2:
        return None
    angles = [value * 2 * pi / 86400 for value in values]
    x = sum(cos(a) for a in angles) / len(angles)
    y = sum(sin(a) for a in angles) / len(angles)
    if hypot(x, y) < 1e-6:
        return None
    return ((atan2(y, x) % (2 * pi)) * 86400 / (2 * pi)) % 86400


def sleep_pattern(rows, lower, upper, zone):
    groups = {"night": [], "day": []}
    excluded = 0
    for row in rows:
        start, end = row["start"], row["end"]
        if not lower <= start < upper:
            continue
        if end is None or end > upper or end.timestamp() <= start.timestamp():
            excluded += 1
            continue
        local_start = start.astimezone(zone)
        groups["day" if 6 <= local_start.hour < 18 else "night"].append(row)
    result = {}
    for key, items in groups.items():
        means = {}
        for field in ("start", "end"):
            clocks = [row[field].astimezone(zone) for row in items]
            means[field] = circular_seconds(
                [
                    v.hour * 3600 + v.minute * 60 + v.second + v.microsecond / 1e6
                    for v in clocks
                ]
            )
        result[key] = dict(
            count=len(items),
            days=len({r["start"].astimezone(zone).date() for r in items}),
            start=means["start"],
            end=means["end"],
            duration=(
                sum(r["end"].timestamp() - r["start"].timestamp() for r in items)
                / len(items)
                if len(items) >= 2
                else None
            ),
        )
    return dict(groups=result, excluded=excluded)
