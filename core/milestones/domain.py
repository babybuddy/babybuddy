"""Calendar windows and historical milestone states, independent of Django."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP


@dataclass(frozen=True)
class Milestone:
    code: str
    text: object
    source: str
    reference_type: str
    minimum: str | None
    maximum: str


def shift_month(day: date, months: int) -> date:
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1]))


def age_date(birth: date, months: str) -> date:
    """Interpolate fractional reference months between calendar anniversaries."""
    age = Decimal(months)
    whole = int(age)
    start = shift_month(birth, whole)
    end = shift_month(birth, whole + 1)
    days = ((age - whole) * (end - start).days).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )
    return start + timedelta(days=int(days))


def calendar_window(day: date) -> tuple[date, date]:
    first = day.replace(day=1)
    return shift_month(first, -1), shift_month(first, 2) - timedelta(days=1)


def project(catalog, birth: date, day: date, achievements: dict) -> list[dict]:
    start, end = calendar_window(day)
    if day < birth:
        return []
    result = []
    for item in catalog:
        expected = age_date(birth, item.maximum)
        begins = age_date(birth, item.minimum) if item.minimum is not None else None
        recorded = achievements.get(item.code)
        attained = recorded is not None and recorded <= day
        overdue = not attained and expected < day
        if overdue or ((begins or expected) <= end and expected >= start):
            result.append(
                {
                    "code": item.code,
                    "starts_on": begins,
                    "expected_on": expected,
                    "achieved_on": recorded,
                    "status": (
                        "achieved" if attained else "overdue" if overdue else "expected"
                    ),
                }
            )
    return sorted(
        result,
        key=lambda row: (row["status"] != "overdue", row["expected_on"], row["code"]),
    )
