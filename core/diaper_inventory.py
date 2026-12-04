"""Descriptive diaper consumption; no clinical interpretation or size equivalence."""

from datetime import timedelta

SIZE_IDS = tuple(f"size_{index:02}" for index in range(1, 8))
BRAZIL_LABELS = dict(zip(SIZE_IDS, ("RN", "RN+", "P", "M", "G", "XG", "XXG")))
WINDOW_DAYS = 14
MIN_DAYS = 3
MIN_RECORDS = 12


def forecast(times, balance, now, zone, alert_days):
    """Use complete civil days, retaining empty days in the denominator."""
    dates = [value.astimezone(zone).date() for value in times if value <= now]
    today = now.astimezone(zone).date()
    start = (
        max(today - timedelta(days=WINDOW_DAYS), min(dates) + timedelta(days=1))
        if dates
        else today
    )
    days = max(0, (today - start).days)
    observed = [day for day in dates if start <= day < today]
    count = len(observed)
    mean = count / days if days else None
    sufficient = days >= MIN_DAYS and count >= MIN_RECORDS
    remaining = max(0, balance) / mean if sufficient and mean else None
    end = now + timedelta(days=remaining) if remaining is not None else None
    return {
        "daily_average": mean,
        "days_remaining": remaining,
        "estimated_end": end.isoformat() if end else None,
        "sample_days": days,
        "sample_records": count,
        "empty_days": days - len(set(observed)),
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
