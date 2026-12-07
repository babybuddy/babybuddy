"""Isolated contracts for themes, long periods and illustrated content."""

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo
from django.test import SimpleTestCase, override_settings
from django.core.exceptions import ValidationError
from django.utils import translation
from pydantic import ValidationError as SchemaError
from api_v2.pdf_reports import ReportInput
from reports.pdf import (
    domain,
    gentle,
    options,
    service,
    story_queries,
    sleep_queries,
    sleep_clock,
)
from reports.sleep_pattern import circular_seconds, sleep_pattern
from reports.tests.test_pdf_unit import example, NOW


class OptionTests(SimpleTestCase):
    def test_translated_frontend_options(self):
        from dashboard.workspace.i18n import messages

        with translation.override("pt-br"):
            self.assertEqual(messages()["PDF theme"], "Tema do PDF")
            self.assertEqual(messages()["365 days (1 year)"], "365 dias (1 ano)")

    def test_days_strict_bounds_and_themes(self):
        for days in (1, 8, 90, 180, 365):
            payload = ReportInput(
                child_id=1, days=days, end_date=NOW.date(), theme="pink"
            )
            self.assertEqual(
                domain.period(payload.end_date, days)[0],
                NOW.date() - timedelta(days=days - 1),
            )
            summary = domain.summarize(example(days))
            self.assertLessEqual(len(summary["sections"][0]["buckets"]), 13)
        for days in (0, 366, -1, True, 1.5, "30"):
            with self.assertRaises((SchemaError, ValueError)):
                ReportInput(child_id=1, days=days, end_date=NOW.date())
            with self.assertRaises(ValueError):
                domain.period(NOW.date(), days)
        for theme in options.THEMES:
            self.assertEqual(options.validate_theme(theme), theme)
        with self.assertRaises(ValueError):
            options.validate_theme("secret")
        with self.assertRaises(SchemaError):
            ReportInput(child_id=1, days=365, end_date=NOW.date(), theme="secret")

    @override_settings(CELERY_ENABLED=True)
    def test_service_persists_theme_and_calls_authorized_enrichment(self):
        with (
            patch.object(service, "authorize"),
            patch.object(service, "Child"),
            patch.object(service, "PDFReport") as model,
            patch.object(service, "snapshot", return_value=(example(), [])),
            patch.object(service, "enrich_story") as enrich,
            patch.object(service, "append_sleep_window") as sleep,
            patch.object(service.timezone, "localdate", return_value=NOW.date()),
        ):
            service.create_report("user", 1, 365, NOW.date(), "en", "blue")
            self.assertEqual(model.objects.create.call_args.kwargs["theme"], "blue")
            enrich.assert_called_once()
            sleep.assert_called_once()
            for days, theme in ((366, "blue"), (7, "bad")):
                with self.assertRaises(ValidationError):
                    service.create_report("user", 1, days, NOW.date(), theme=theme)


class SleepPatternTests(SimpleTestCase):
    def test_circular_means_midnight_undefined_and_insufficient(self):
        self.assertIsNone(circular_seconds([]))
        self.assertIsNone(circular_seconds([1]))
        self.assertIsNone(circular_seconds([0, 43200]))
        self.assertAlmostEqual(circular_seconds([23 * 3600, 3600]) % 86400, 0, places=6)
        self.assertEqual(sleep_clock.clock_label(86399), "00:00")
        self.assertEqual(sleep_clock.clock_label(7 * 3600 + 30 * 60), "07:30")

    def test_day_night_boundaries_cutoff_and_dst_duration(self):
        zone = ZoneInfo("America/New_York")
        lower = datetime(2026, 3, 1, tzinfo=zone)
        upper = lower + timedelta(days=20)

        def row(day, hour, end_hour):
            return dict(
                start=datetime(2026, 3, day, hour, tzinfo=zone),
                end=datetime(2026, 3, day, end_hour, tzinfo=zone),
            )

        rows = [
            row(2, 6, 7),
            row(3, 17, 18),
            row(4, 18, 19),
            row(5, 5, 6),
            row(8, 1, 4),
        ]
        rows += [
            dict(start=lower - timedelta(seconds=1), end=lower),
            dict(start=upper, end=upper),
            dict(start=lower, end=None),
            dict(start=lower, end=lower),
            dict(start=lower, end=upper + timedelta(seconds=1)),
        ]
        result = sleep_pattern(rows, lower, upper, zone)
        self.assertEqual(result["excluded"], 3)
        self.assertEqual(result["groups"]["day"]["count"], 2)
        self.assertEqual(result["groups"]["night"]["count"], 3)
        self.assertEqual(result["groups"]["night"]["duration"], 4800)
        self.assertEqual(
            sleep_pattern([row(2, 6, 7)], lower, upper, zone)["groups"]["day"][
                "duration"
            ],
            None,
        )

    def test_clock_shows_sun_moon_and_missing_average_without_fabrication(self):
        pattern = dict(
            start="2026-09-02",
            end="2026-11-30",
            excluded=2,
            groups={
                "night": dict(
                    start=23 * 3600, end=6 * 3600, duration=7 * 3600, count=2, days=2
                ),
                "day": dict(start=None, end=None, duration=None, count=1, days=1),
            },
        )
        self.assertEqual(sleep_clock.clock_html(None), "")
        with translation.override("en"):
            html = sleep_clock.clock_html(pattern)
            for text in (
                "23:00",
                "06:00",
                "Last 90 days",
                "Night sleep",
                "Daytime sleep",
                "Not enough records",
                "#fff1cd",
                "#e9edf6",
            ):
                self.assertIn(text, html)
            pattern["groups"]["day"].update(count=2, duration=3600)
            self.assertIn(
                "do not have a defined circular mean", sleep_clock.clock_html(pattern)
            )

    def test_independent_ninety_day_query_and_permissions(self):
        user = MagicMock()
        child = NS(pk=1)
        with (
            patch.object(sleep_queries, "Sleep") as model,
            patch.object(sleep_queries.timezone, "now", return_value=NOW),
        ):
            model.objects.filter.return_value.values.return_value = [
                dict(
                    start=NOW - timedelta(hours=2),
                    end=NOW - timedelta(hours=1),
                    nap=False,
                )
            ]
            for days in (7, 365):
                data = example(days)
                permissions = []
                sleep_queries.append_sleep_window(user, child, data, permissions, "UTC")
                self.assertEqual(data["sleep_pattern"]["start"], "2026-09-02")
                self.assertEqual(permissions, ["core.view_sleep"])
                sleep_queries.append_sleep_window(user, child, data, permissions, "UTC")
                self.assertEqual(len(permissions), 1)
            model.objects.filter.return_value.values.return_value = []
            permissions = []
            sleep_queries.append_sleep_window(
                user, child, example(), permissions, "UTC"
            )
            self.assertEqual(permissions, [])
            user.has_perm.return_value = False
            data = example()
            sleep_queries.append_sleep_window(user, child, data, [], "UTC")
            self.assertNotIn("sleep_pattern", data)


class StoryQueryTests(SimpleTestCase):
    def test_authorized_details_and_bounded_annual_agenda(self):
        user = MagicMock()
        child = NS(pk=1)
        dose = dict(
            id="a",
            title="Medicine",
            at=NOW.isoformat(),
            detail="1 mL",
            status="given",
            treatment_id=1,
            taken_at=NOW.isoformat(),
        )
        event = dict(title="Visit", at=NOW.isoformat(), detail="Office")
        with (
            patch.object(story_queries, "DiaperChange") as diapers,
            patch.object(story_queries, "Pumping") as pumping,
            patch.object(
                story_queries,
                "upcoming",
                return_value=dict(doses=[dose], events=[event]),
            ) as agenda,
            patch.object(story_queries.timezone, "now", return_value=NOW),
        ):
            diapers.objects.filter.return_value.values.return_value = [
                dict(wet=True, solid=True, rash_cream=True, rash_severity="mild")
            ]
            pumping.objects.filter.return_value.values.return_value = [
                dict(amount=40, amount_unit="ml")
            ]
            data = example(365)
            permissions = ["core.view_pumping"]
            story_queries.enrich_story(user, child, data, permissions, "UTC")
            self.assertEqual(len(data["story"]["diapers"]), 1)
            self.assertEqual(len(permissions), 5)
            self.assertEqual(agenda.call_count, 12)
            for call in agenda.call_args_list:
                self.assertLessEqual(
                    call.kwargs["end"] - call.kwargs["begin"], timedelta(days=31)
                )
            user.has_perm.return_value = False
            agenda.return_value = dict(doses=[], events=[])
            data = example()
            story_queries.enrich_story(user, child, data, [], "UTC")
            self.assertEqual(
                data["story"], dict(diapers=[], pumping=[], doses=[], events=[])
            )


class GentleTests(SimpleTestCase):
    def setUp(self):
        mock = patch.object(
            gentle.Path,
            "read_text",
            return_value='<svg fill="__ACCENT__" stroke="__WASH__"></svg>',
        )
        mock.start()
        self.addCleanup(mock.stop)

    def test_illustrations_escaping_growth_typed_amounts_and_optional_data(self):
        data = example(365)
        kinds = [
            "Feeding",
            "Weight",
            "Height",
            "Head Circumference",
            "Estimated BMI",
            "Developmental milestones",
            "Activities and discoveries",
            "Tummy Time",
            "Diaper Changes",
            "Temperature",
            "Incidents",
            "Medication",
            "Pumping",
            "Notes",
        ]
        for kind in kinds:
            row = dict(
                kind=kind,
                day=data["end"],
                hour=10,
                value=None,
                unit="",
                detail="<img src=x> & story",
            )
            if kind in gentle.SOURCES:
                row.update(measurement=4, measurement_unit="kg")
            if kind == "Incidents":
                row["incident"] = dict(
                    at=NOW.isoformat(),
                    situation="<bad>",
                    intensity="Mild",
                    notes="Full note",
                )
            data["records"].append(row)
        data["growth"] = {
            kind: [dict(name="P50", x=[data["start"], data["end"]], y=[3, 5])]
            for kind in gentle.SOURCES
        }
        data["reference_sex"] = "girl"
        data["feeding_summary"] = dict(
            breast_count=2,
            breast_seconds=600,
            breakdown=dict(
                sides={
                    "left breast": dict(count=1, seconds=200),
                    "both breasts": dict(count=1, seconds=400),
                },
                amounts=[
                    dict(type="formula", volume=dict(value=120, unit="mL"), weight=None)
                ],
            ),
            foods=[
                dict(name="Apple", uses=2, volume=None, weight=dict(value=80, unit="g"))
            ],
        )
        data["story"] = dict(
            diapers=[dict(wet=True, solid=False)],
            pumping=[
                dict(amount=25, amount_unit="ml"),
                dict(amount=20, amount_unit=""),
            ],
            doses=[
                dict(
                    treatment_id=1,
                    title="<medicine>",
                    status=s,
                    at=NOW.isoformat(),
                    detail="dose",
                )
                for s in ("given", "skipped", "pending")
            ],
            events=[dict(title="Visit", at=NOW.isoformat(), detail="office")],
        )
        with translation.override("en"):
            for theme in ("blue", "pink"):
                html = gentle.report_html(data, domain.summarize(data), theme)
                for text in (
                    "WHO reference curves",
                    "120 mL",
                    "80 g",
                    "25.00 mL",
                    "Full note",
                    "&lt;medicine&gt;",
                    "&lt;img src=x&gt;",
                    "Not given",
                ):
                    self.assertIn(text, html)
                self.assertNotIn("<img src=x>", html)
                self.assertIn(gentle.PALETTES[theme]["accent"], html)
            minimal = example()
            html = gentle.report_html(minimal, domain.summarize(minimal), "pink")
            self.assertNotIn("WHO reference curves", html)
            minimal["story"] = data["story"]
            self.assertIn(
                "Treatment",
                gentle.report_html(minimal, domain.summarize(minimal), "blue"),
            )
            data["growth"] = {}
            data["reference_sex"] = "boy"
            data["corrected_age"] = True
            self.assertIn(
                "WHO reference is unavailable",
                gentle.report_html(data, domain.summarize(data), "blue"),
            )
            with self.assertRaises(ValueError):
                gentle.report_html(data, domain.summarize(data), "bad")
