"""Descriptive size planning, not a clinical growth prediction.

Sources, formulas and limitations: feature 058-diaper-size-forecast-and-rash.
"""

from datetime import date, timedelta
from math import ceil, isfinite

from reports.care_analysis import growth_change

SOURCES = (
    {
        "name": "Pampers Brasil",
        "url": "https://www.pampers.com.br/bebe/trocando-fralda/como-saber-qual-tamanho-de-fralda-usar",
        "ranges": ((None, 4), (None, 5), (5, 8), (6, 10), (9, 13), (11, 15), (14, 18)),
    },
    {
        "name": "Huggies Brasil",
        "url": "https://www.huggies.com.br/fraldas",
        "ranges": (None, None, (3.5, 6), (5.5, 9.5), (9, 12), (12, 15), (14, 18)),
    },
)
SIZE_IDS = tuple(f"size_{index:02}" for index in range(1, 8))
HORIZON_DAYS = 30


def size_reference(size):
    if size not in SIZE_IDS:
        return None
    index = SIZE_IDS.index(size)
    sources = [
        {
            "name": source["name"],
            "url": source["url"],
            "min_kg": limits[0],
            "max_kg": limits[1],
        }
        for source in SOURCES
        if (limits := source["ranges"][index]) is not None
    ]

    def mean(key):
        values = [source[key] for source in sources if source[key] is not None]
        return sum(values) / len(values) if values else None

    return {
        "min_kg": mean("min_kg"),
        "max_kg": mean("max_kg"),
        "sources": sources,
        "checked_on": "2026-12-05",
    }


def forecast(points, size, today):
    """Project the last two distinct measured days, bounded by 30 days."""
    reference = size_reference(size)
    result = {
        "status": "unconfigured" if reference is None else "insufficient",
        "reference": reference,
        "next_size": (
            SIZE_IDS[SIZE_IDS.index(size) + 1] if size in SIZE_IDS[:-1] else None
        ),
        "latest_weight_kg": None,
        "latest_on": None,
        "estimated_weight_kg": None,
        "estimated_on": today.isoformat(),
        "change_on": None,
        "days_until_change": None,
        "horizon_days": HORIZON_DAYS,
        "valid_until": None,
    }
    valid = sorted(
        [
            (at, value)
            for at, value in points
            if at <= today.isoformat() and isfinite(value) and value > 0
        ],
        key=lambda point: point[0],
    )
    if not valid or reference is None:
        return result
    latest, weight = valid[-1]
    result.update(latest_weight_kg=weight, latest_on=latest)
    latest_day = date.fromisoformat(latest)
    until = latest_day + timedelta(days=HORIZON_DAYS)
    result["valid_until"] = until.isoformat()
    if today > until:
        return result | {"status": "stale"}
    trend = growth_change(valid)
    if trend is None:
        return result
    rate = trend["daily"]
    estimated = weight + rate * (today - latest_day).days
    if not isfinite(estimated) or estimated <= 0:
        return result | {"status": "invalid_trend"}
    result["estimated_weight_kg"] = estimated
    limit = reference["max_kg"]
    if limit is None:
        return result | {"status": "no_upper_bound"}
    if estimated >= limit:
        return result | {"status": "reached", "days_until_change": 0}
    if rate <= 0:
        return result | {"status": "not_increasing"}
    days = (limit - estimated) / rate
    if not isfinite(days) or days > (until - today).days:
        return result | {"status": "beyond_horizon"}
    days = ceil(days)
    return result | {
        "status": "estimated",
        "days_until_change": days,
        "change_on": (today + timedelta(days=days)).isoformat(),
    }
