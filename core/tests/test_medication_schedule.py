"""Pure schedule regression tests; no database or wall clock access."""

from datetime import datetime, time, timedelta, timezone
from unittest import TestCase
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from core.medications.domain.schedule import (
    Schedule,
    occurrences,
    instant,
    local_instant,
    LocalTimeConflict,
)

UTC = timezone.utc
START = datetime(2026, 1, 1, tzinfo=UTC)


class ScheduleTests(TestCase):
    def test_interval_preserves_origin_and_exclusive_end(self):
        schedule = Schedule(START, "UTC", START + timedelta(hours=25), 480)
        self.assertEqual(
            occurrences(schedule, START - timedelta(days=1), START + timedelta(days=2)),
            tuple(START + timedelta(hours=h) for h in (0, 8, 16, 24)),
        )
        self.assertEqual(
            occurrences(
                schedule, START + timedelta(minutes=1), START + timedelta(hours=16)
            ),
            (START + timedelta(hours=8),),
        )
        self.assertEqual(
            occurrences(schedule, START + timedelta(days=2), START + timedelta(days=3)),
            (),
        )

    def test_continuous_windows_are_repeatable(self):
        schedule = Schedule(START, "UTC", interval_minutes=60)
        expected = (START, START + timedelta(hours=1))
        self.assertEqual(
            occurrences(schedule, START, START + timedelta(hours=2)), expected
        )
        self.assertEqual(
            occurrences(schedule, START, START + timedelta(hours=2)), expected
        )

    def test_daily_local_times_cross_midnight(self):
        schedule = Schedule(START, "America/Sao_Paulo", daily_times=(time(22), time(8)))
        self.assertEqual(
            occurrences(schedule, START, START + timedelta(days=1)),
            (START + timedelta(hours=1), START + timedelta(hours=11)),
        )
        self.assertEqual(
            occurrences(
                schedule, START + timedelta(hours=12), START + timedelta(days=1)
            ),
            (),
        )

    def test_rejects_ambiguous_and_nonexistent_local_times(self):
        zone = ZoneInfo("America/New_York")
        for local in [datetime(2026, 3, 8, 2, 30), datetime(2026, 11, 1, 1, 30)]:
            with self.assertRaises(LocalTimeConflict) as error:
                local_instant(local, zone)
            self.assertEqual(error.exception.local, local)
            self.assertEqual(error.exception.zone, zone.key)
        schedule = Schedule(
            datetime(2026, 3, 8, tzinfo=UTC), zone.key, daily_times=(time(2, 30),)
        )
        with self.assertRaises(LocalTimeConflict):
            occurrences(schedule, schedule.start, schedule.start + timedelta(days=1))

    def test_elapsed_interval_is_stable_across_dst(self):
        start = datetime(2026, 3, 8, 1, tzinfo=ZoneInfo("America/New_York"))
        result = occurrences(
            Schedule(start, "America/New_York", interval_minutes=60),
            start,
            instant(start) + timedelta(hours=3),
        )
        self.assertEqual([t.astimezone(start.tzinfo).hour for t in result], [1, 3, 4])

    def test_invalid_contracts_fail_before_generation(self):
        with self.assertRaises(ValueError):
            instant(datetime(2026, 1, 1))
        with self.assertRaises(ZoneInfoNotFoundError):
            Schedule(START, "Invalid/Zone", interval_minutes=60)
        for kwargs in [
            {},
            {"end": START, "interval_minutes": 60},
            {"interval_minutes": 0},
            {"interval_minutes": True},
            {"interval_minutes": 1.5},
            {"interval_minutes": 60, "daily_times": (time(8),)},
            {"daily_times": (time(8), time(8))},
            {"daily_times": (time(8, 0, 1),)},
            {"daily_times": (time(8, tzinfo=UTC),)},
        ]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Schedule(START, "UTC", **kwargs)
        schedule = Schedule(START, "UTC", interval_minutes=60)
        for end in [START, START - timedelta(days=1), START + timedelta(days=63)]:
            with self.assertRaises(ValueError):
                occurrences(schedule, START, end)
