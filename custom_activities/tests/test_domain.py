"""Deterministic activity rules, with no database, network or wall clock."""

from datetime import datetime, timedelta, timezone
from unittest import TestCase
from zoneinfo import ZoneInfo

from custom_activities.domain import (
    ActivityConflict,
    ActivityPeriod,
    InvalidActivity,
    normalized_name,
    validate_age_range,
    validate_answers,
    validate_fields,
)


class ActivityPeriodTests(TestCase):
    def setUp(self):
        self.start = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
        self.end = self.start + timedelta(minutes=20, seconds=3)

    def test_start_finish_and_repeat_are_independent(self):
        running = ActivityPeriod.start(self.start, now=self.start)
        self.assertIsNone(running.duration)
        completed = running.finish(self.end, now=self.end)
        self.assertEqual(completed.duration, timedelta(minutes=20, seconds=3))
        self.assertIsNone(running.ended_at)
        repeated = ActivityPeriod.start(self.end, now=self.end)
        self.assertIsNone(repeated.duration)
        self.assertEqual(completed.started_at, self.start)

    def test_same_finish_is_idempotent_but_different_finish_conflicts(self):
        record = ActivityPeriod(self.start).finish(self.end, now=self.end)
        self.assertIs(record.finish(self.end, now=self.end), record)
        with self.assertRaises(ActivityConflict):
            record.finish(
                self.end + timedelta(seconds=1), now=self.end + timedelta(seconds=1)
            )

    def test_invalid_and_naive_timestamps(self):
        with self.assertRaises(InvalidActivity):
            ActivityPeriod.start(self.end, now=self.start)
        for start, now in (
            (self.start.replace(tzinfo=None), self.end),
            (self.start, self.end.replace(tzinfo=None)),
        ):
            with self.subTest(start=start, now=now), self.assertRaises(InvalidActivity):
                ActivityPeriod.start(start, now=now)
        for end in (
            self.start - timedelta(seconds=1),
            self.end + timedelta(seconds=1),
            self.end.replace(tzinfo=None),
        ):
            with self.subTest(end=end), self.assertRaises(InvalidActivity):
                ActivityPeriod(self.start).finish(end, now=self.end)
        with self.assertRaises(InvalidActivity):
            _ = ActivityPeriod(self.end, self.start).duration
        with self.assertRaises(InvalidActivity):
            _ = ActivityPeriod(self.start, self.end.replace(tzinfo=None)).duration

    def test_same_instant_and_different_timezones(self):
        self.assertEqual(
            ActivityPeriod(self.start).finish(self.start, now=self.start).duration,
            timedelta(0),
        )
        local_end = self.end.astimezone(timezone(timedelta(hours=-3)))
        self.assertEqual(
            ActivityPeriod(self.start).finish(local_end, now=self.end).duration,
            self.end - self.start,
        )

    def test_daylight_saving_fold_measures_elapsed_time(self):
        zone = ZoneInfo("America/New_York")
        first = datetime(2026, 11, 1, 1, 30, tzinfo=zone, fold=0)
        second = datetime(2026, 11, 1, 1, 30, tzinfo=zone, fold=1)
        record = ActivityPeriod.start(first, now=first).finish(second, now=second)
        self.assertEqual(record.duration, timedelta(hours=1))
        with self.assertRaises(InvalidActivity):
            ActivityPeriod.start(second, now=first)
        with self.assertRaises(ActivityConflict):
            record.finish(first, now=second)


class ActivityDefinitionTests(TestCase):
    def field(self, kind="text", **kwargs):
        return {"id": "answer", "label": "Answer", "kind": kind, **kwargs}

    def test_optional_checklist_tasks(self):
        fields = [self.field("task")]
        self.assertEqual(validate_answers(fields, {}), {"answer": False})
        for status in (True, False):
            self.assertEqual(
                validate_answers(fields, {"answer": status}), {"answer": status}
            )
        for invalid in ("yes", 1, None, ""):
            with self.assertRaises(InvalidActivity):
                validate_answers(fields, {"answer": invalid})
        with self.assertRaises(InvalidActivity):
            validate_fields([self.field("task", required=True)])

    def test_name_normalization_and_age_limits(self):
        self.assertEqual(normalized_name("  BALL Play  "), "ball play")
        self.assertEqual(normalized_name("ＣＡＴ"), "cat")
        self.assertNotEqual(normalized_name("a"), normalized_name("á"))
        for value in (" ", "x" * 121):
            with self.assertRaises(InvalidActivity):
                normalized_name(value)
        for bounds in ((None, None), (0, None), (None, 0), (2, 4), (2, 2)):
            validate_age_range(*bounds)
        for bounds in ((-1, None), (True, None), (1.5, 3), (4, 2), (None, "3")):
            with self.assertRaises(InvalidActivity):
                validate_age_range(*bounds)

    def test_valid_field_types(self):
        for kind in ("text", "multiline", "number", "boolean"):
            validate_fields([self.field(kind)])
        validate_fields([self.field("choice", options=[{"id": "a", "label": "First"}])])
        validate_fields([])

    def test_invalid_field_metadata(self):
        invalid = [None, {}, [self.field()] * 21, [None], [self.field(extra=True)]]
        for updates in (
            {"id": ""},
            {"id": "é"},
            {"id": "x" * 65},
            {"id": []},
            {"label": " "},
            {"label": 1},
            {"label": "x" * 121},
            {"kind": "file"},
            {"kind": []},
            {"required": "yes"},
            {"options": {}},
            {"options": ["x"]},
        ):
            invalid.append([self.field() | updates])
        invalid.append([self.field(), self.field()])
        for fields in invalid:
            with self.subTest(fields=fields), self.assertRaises(InvalidActivity):
                validate_fields(fields)

    def test_invalid_choices(self):
        invalid = [
            [],
            [{}] * 31,
            ["a"],
            [{"id": "a"}],
            [{"id": "a", "label": "A", "extra": 1}],
            [{"id": [], "label": "A"}],
            [{"id": "", "label": "A"}],
            [{"id": "x" * 65, "label": "A"}],
            [{"id": "a", "label": " "}],
            [{"id": "a", "label": 5}],
            [{"id": "a", "label": "x" * 121}],
            [{"id": "a", "label": "A"}] * 2,
        ]
        for options in invalid:
            with self.subTest(options=options), self.assertRaises(InvalidActivity):
                validate_fields([self.field("choice", options=options)])

    def test_required_and_optional_answers(self):
        for value in (None, "", "   "):
            self.assertEqual(validate_answers([self.field()], {"answer": value}), {})
            with self.assertRaises(InvalidActivity):
                validate_answers([self.field(required=True)], {"answer": value})
        self.assertEqual(validate_answers([self.field()], {}), {})
        for answers in ([], {"unexpected": 1}):
            with self.assertRaises(InvalidActivity):
                validate_answers([], answers)

    def test_text_limits_and_no_mutation(self):
        fields = [self.field()]
        answers = {"answer": "Hello"}
        self.assertEqual(validate_answers(fields, answers), answers)
        for kind, limit in (("text", 255), ("multiline", 10000)):
            self.assertEqual(
                validate_answers([self.field(kind)], {"answer": "x" * limit}),
                {"answer": "x" * limit},
            )
            for value in (False, 0, [], "x" * (limit + 1)):
                with self.assertRaises(InvalidActivity):
                    validate_answers([self.field(kind)], {"answer": value})

    def test_boolean_requires_explicit_boolean_including_false(self):
        fields = [self.field("boolean", required=True)]
        for value in (True, False):
            self.assertEqual(
                validate_answers(fields, {"answer": value}), {"answer": value}
            )
        for value in (0, 1, "false"):
            with self.assertRaises(InvalidActivity):
                validate_answers(fields, {"answer": value})

    def test_canonical_decimal_without_float_precision_loss(self):
        fields = [self.field("number", required=True)]
        for value, expected in (
            (0, "0"),
            (10, "10"),
            ("1.25", "1.25"),
            ("1e2", "100"),
            ("-0.5", "-0.5"),
        ):
            self.assertEqual(
                validate_answers(fields, {"answer": value}), {"answer": expected}
            )
        for value in (
            False,
            1.5,
            [],
            "x" * 65,
            "no",
            "NaN",
            "Infinity",
            "1e13",
            "0.0000001",
            "1e999999",
            "1e999999999",
            "1,5",
        ):
            with self.subTest(value=value), self.assertRaises(InvalidActivity):
                validate_answers(fields, {"answer": value})

    def test_choice_uses_stable_id(self):
        fields = [self.field("choice", options=[{"id": "first", "label": "First"}])]
        self.assertEqual(
            validate_answers(fields, {"answer": "first"}), {"answer": "first"}
        )
        for value in ("First", [], False):
            with self.assertRaises(InvalidActivity):
                validate_answers(fields, {"answer": value})
