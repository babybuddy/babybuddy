"""Descriptive diaper consumption; no clinical interpretation or size equivalence."""

from datetime import timedelta

SIZE_IDS = tuple(f"size_{index:02}" for index in range(1, 8))
BRAZIL_LABELS = dict(zip(SIZE_IDS, ("RN", "RN+", "P", "M", "G", "XG", "XXG")))
WINDOW_HOURS = 7 * 24


def forecast(times, balance, now, zone, alert_days):
    """Daily consumption over up to seven days, available from the first event."""
    valid = [value for value in times if value <= now]
    first = min(valid) if valid else None
    hours = (now - first).total_seconds() / 3600 if first else 0
    days = max(1, min(WINDOW_HOURS / 24, hours / 24))
    observed = [
        value for value in valid if value >= now - timedelta(hours=WINDOW_HOURS)
    ]
    count = len(observed)
    mean = count / days if count else None
    sufficient = count > 0
    remaining = max(0, balance) / mean if mean else None
    end = now + timedelta(days=remaining) if remaining is not None else None
    dates = {value.astimezone(zone).date() for value in observed}
    return {
        "daily_average": mean,
        "days_remaining": remaining,
        "estimated_end": end.isoformat() if end else None,
        "sample_days": int(days) if first else 0,
        "sample_records": count,
        "empty_days": max(0, int(days) - len(dates)),
        "sufficient_data": sufficient,
        "status": (
            "empty"
            if balance <= 0
            else (
                "low"
                if remaining is not None and remaining <= alert_days
                else "ok" if sufficient else "insufficient"
            )
        ),
    }


# A regional catalog is a presentation mapping, never a universal fit conversion.
# Add a region only with documented manufacturer-specific evidence where needed.
REGIONAL_SIZE_LABELS = {"BR": BRAZIL_LABELS}


def regional_catalog(language):
    parts = (language or "").replace("_", "-").split("-")
    requested = next((part.upper() for part in parts[1:] if len(part) == 2), "BR")
    region = requested if requested in REGIONAL_SIZE_LABELS else "BR"
    return region, REGIONAL_SIZE_LABELS[region]
