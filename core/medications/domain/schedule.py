"""Generate bounded medication schedules without changing prescribed intervals."""

from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

UTC = timezone.utc


def instant(value: datetime) -> datetime:
    """Require an explicit offset at every temporal boundary."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("An explicit time zone is required.")
    return value.astimezone(UTC)


@dataclass(frozen=True)
class Schedule:
    start: datetime
    zone: str
    end: datetime | None = None
    interval_minutes: int | None = None
    daily_times: tuple[time, ...] = ()

    def __post_init__(self):
        start = instant(self.start)
        ZoneInfo(self.zone)
        if self.end is not None and instant(self.end) <= start:
            raise ValueError("End must follow start.")
        if (self.interval_minutes is None) == (not self.daily_times):
            raise ValueError("Choose exactly one frequency.")
        if self.interval_minutes is not None and (
            type(self.interval_minutes) is not int or self.interval_minutes <= 0
        ):
            raise ValueError("Interval must be a positive whole number of minutes.")
        if len(set(self.daily_times)) != len(self.daily_times):
            raise ValueError("Daily times must be unique.")
        if any(
            t.tzinfo is not None or t.second or t.microsecond for t in self.daily_times
        ):
            raise ValueError("Daily times must be local hours and minutes.")


class LocalTimeConflict(ValueError):
    """A local wall time requires the user's explicit resolution."""

    def __init__(self, local: datetime, zone: str):
        self.local = local
        self.zone = zone
        super().__init__(f"Review local time {local.isoformat()} in {zone}.")


def local_instant(local: datetime, zone: ZoneInfo) -> datetime:
    candidates = {
        local.replace(tzinfo=zone, fold=fold).astimezone(UTC)
        for fold in (0, 1)
        if local.replace(tzinfo=zone, fold=fold)
        .astimezone(UTC)
        .astimezone(zone)
        .replace(tzinfo=None)
        == local
    }
    if len(candidates) != 1:
        raise LocalTimeConflict(local, zone.key)
    return candidates.pop()


def occurrences(
    schedule: Schedule, begin: datetime, end: datetime
) -> tuple[datetime, ...]:
    """Return UTC instants in a half-open window, limited to 62 elapsed days."""
    begin, end = instant(begin), instant(end)
    if end <= begin or end - begin > timedelta(days=62):
        raise ValueError("Choose an increasing window of at most 62 days.")
    begin = max(begin, instant(schedule.start))
    end = min(end, instant(schedule.end)) if schedule.end else end
    if begin >= end:
        return ()
    if schedule.interval_minutes is not None:
        step = timedelta(minutes=schedule.interval_minutes)
        origin = instant(schedule.start)
        index, remainder = divmod(begin - origin, step)
        current = origin + (index + bool(remainder)) * step
        result = []
        while current < end:
            result.append(current)
            current += step
        return tuple(result)
    zone = ZoneInfo(schedule.zone)
    day = begin.astimezone(zone).date()
    last_day = end.astimezone(zone).date()
    result = []
    while day <= last_day:
        for clock in sorted(schedule.daily_times):
            local = datetime.combine(day, clock)
            # Ignore wall times outside the requested local boundaries before
            # asking for DST resolution of an otherwise irrelevant occurrence.
            if local < begin.astimezone(zone).replace(tzinfo=None):
                continue
            if local >= end.astimezone(zone).replace(tzinfo=None):
                continue
            candidate = local_instant(local, zone)
            if begin <= candidate < end:
                result.append(candidate)
        day += timedelta(days=1)
    return tuple(sorted(result))
