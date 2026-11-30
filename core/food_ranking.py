"""Deterministic quick-access ranking with more weight on use than ratings."""


def favorite_foods(rows, limit=5):
    used = [row for row in rows if row["uses"] > 0]
    maximum = max((row["uses"] for row in used), default=1)

    def score(row):
        return 0.7 * row["uses"] / maximum + 0.3 * (row["rating"] or 0) / 5

    return [
        row["name"]
        for row in sorted(
            used, key=lambda row: (-score(row), -row["uses"], row["name"].casefold())
        )[:limit]
    ]
