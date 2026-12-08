"""Pure feeding summaries, keeping volume, weight and unknown amounts separate."""

from datetime import timezone
from math import isfinite

BREAST_METHODS = {"left breast", "right breast", "both breasts"}


def summarize_feedings(rows, lower, upper):
    lower, upper = lower.astimezone(timezone.utc), upper.astimezone(timezone.utc)
    result = dict(
        count=0,
        active_days=0,
        breast_count=0,
        breast_seconds=0,
        volume=None,
        weight=None,
        unspecified_count=0,
        food_count=0,
        foods=[],
    )
    days, foods = set(), {}

    def add_amount(target, amount, kind):
        if amount is None or not isfinite(amount) or amount < 0:
            return
        if kind in ("volume", "weight"):
            target[kind] = (target[kind] or 0) + amount
        else:
            result["unspecified_count"] += 1

    for row in rows:
        start, end = row["start"].astimezone(timezone.utc), row["end"].astimezone(
            timezone.utc
        )
        breast = row["method"] in BREAST_METHODS
        if breast:
            result["breast_seconds"] += max(
                0, (min(end, upper) - max(start, lower)).total_seconds()
            )
        if not lower <= start < upper:
            continue
        result["count"] += 1
        days.add(row["day"])
        if breast:
            result["breast_count"] += 1
            continue
        portions = row["foods"] if row["type"] == "solid food" else []
        if not portions:
            add_amount(result, row["amount"], row["amount_kind"])
        for portion in portions:
            name = portion["name"]
            food = foods.setdefault(
                name,
                dict(
                    name=name,
                    uses=0,
                    rating=None,
                    rating_count=0,
                    volume=None,
                    weight=None,
                    rating_total=0,
                    days=set(),
                    last_day=row["day"],
                ),
            )
            food["uses"] += 1
            food["days"].add(row["day"])
            food["last_day"] = max(food["last_day"], row["day"])
            rating = portion["rating"]
            if rating is not None and 1 <= rating <= 5:
                food["rating_count"] += 1
                food["rating_total"] += rating
            add_amount(result, portion["amount"], portion["amount_kind"])
            if portion["amount_kind"] in ("volume", "weight"):
                add_amount(food, portion["amount"], portion["amount_kind"])
    for food in foods.values():
        total = food.pop("rating_total")
        food["days_used"] = len(food.pop("days"))
        food["rating"] = total / food["rating_count"] if food["rating_count"] else None
    result["active_days"] = len(days)
    result["food_count"] = len(foods)
    result["foods"] = sorted(
        foods.values(), key=lambda item: (-item["uses"], item["name"].casefold())
    )
    result["leaders"] = {}
    for metric in ("uses", "rating", "volume", "weight"):
        candidates = [food for food in result["foods"] if food[metric] is not None]
        maximum = max((food[metric] for food in candidates), default=None)
        result["leaders"][metric] = [
            food["name"] for food in candidates if food[metric] == maximum
        ]
    return result
