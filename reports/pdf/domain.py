"""Evidence-based summaries over normalized records, without framework dependencies."""

from collections import Counter
from datetime import date, timedelta
from .options import MAX_DAYS


def period(end, days):
    if type(days) is not int or not 1 <= days <= MAX_DAYS:
        raise ValueError("Unsupported period")
    return end - timedelta(days=days - 1), end


def summarize(snapshot):
    start = date.fromisoformat(snapshot["start"])
    end = date.fromisoformat(snapshot["end"])
    records = [
        r for r in snapshot["records"] if start <= date.fromisoformat(r["day"]) <= end
    ]
    if not records:
        return None
    step = 1 if snapshot["days"] <= 7 else 7 if snapshot["days"] <= 90 else 30
    sections = []
    for kind in dict.fromkeys(r["kind"] for r in records):
        items = [r for r in records if r["kind"] == kind]
        counts = Counter(r["day"] for r in items)
        buckets = []
        cursor = start
        while cursor <= end:
            stop = min(cursor + timedelta(days=step - 1), end)
            active = [
                day for day in counts if cursor <= date.fromisoformat(day) <= stop
            ]
            buckets.append(
                {
                    "start": cursor.isoformat(),
                    "end": stop.isoformat(),
                    "count": sum(counts[d] for d in active) if active else None,
                }
            )
            cursor = stop + timedelta(days=1)
        totals = Counter()
        for item in items:
            if item.get("value") is not None:
                totals[item["unit"]] += item["value"]
        hours = Counter(r["hour"] // 6 for r in items)
        measurements = [r for r in items if r.get("measurement") is not None]
        most_common = hours.most_common(2)
        sections.append(
            {
                "kind": kind,
                "measurements": measurements,
                "count": len(items),
                "active_days": len(counts),
                "buckets": buckets,
                "totals": dict(totals),
                "peak": (
                    hours.most_common(1)[0][0]
                    if len(items) >= 3
                    and len(counts) >= 2
                    and not measurements
                    and kind != "Developmental milestones"
                    and (len(most_common) == 1 or most_common[0][1] > most_common[1][1])
                    else None
                ),
                "highlights": (
                    [r for r in items if r.get("detail")]
                    if kind in ("Developmental milestones", "Incidents")
                    else [r for r in items if r.get("detail")][-5:]
                ),
            }
        )
    return {
        "count": sum(r["kind"] != "Estimated BMI" for r in records),
        "active_days": len({r["day"] for r in records}),
        "sections": sections,
    }
