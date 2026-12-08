"""Deterministic unit coverage with ORM and clocks replaced at boundaries."""

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch
from django.core.exceptions import PermissionDenied
from django.test import SimpleTestCase
from django.utils.translation import override
from ninja.errors import HttpError
from reports.care_analysis import estimate_on, growth_change, feeding_comparison
from reports.care_analysis_presentation import growth_section, feeding_section
from reports import care_analysis_queries as queries
from reports.pdf.care_insights import insights_html
from api_v2 import care_insights as api

NOW = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)


class CareAnalysisTests(SimpleTestCase):
    def test_estimated_weight_on_date_is_not_a_recorded_measurement(self):
        points = [("2026-11-27", 3.2), ("2026-12-03", 3.45)]
        analysis = growth_change(points)
        self.assertAlmostEqual(estimate_on(analysis, date(2026, 12, 5)), 3.5333333333)
        self.assertEqual(estimate_on(analysis, date(2026, 12, 3)), 3.45)
        self.assertIsNone(estimate_on(analysis, date(2026, 12, 2)))
        self.assertIsNone(estimate_on(None, date(2026, 12, 5)))
        for daily in [-10, float("inf"), float("nan")]:
            self.assertIsNone(
                estimate_on(analysis | {"daily": daily}, date(2026, 12, 5))
            )
        self.assertEqual(points, [("2026-11-27", 3.2), ("2026-12-03", 3.45)])

    def test_growth_gain_loss_stability_and_invalid_measurements(self):
        for after, delta in [(6, 1), (4, -1), (5, 0)]:
            result = growth_change([("2026-12-01", after), ("2026-11-01", 5)])
            self.assertEqual(result["delta"], delta)
            self.assertEqual(result["days"], 30)
            self.assertEqual(result["projected"], after + delta)
            self.assertEqual(result["percent"], delta * 20)
            self.assertEqual(result["projected_on"], "2026-12-31")
        self.assertIsNone(growth_change([]))
        self.assertIsNone(growth_change([("2026-12-01", 5), ("2026-12-01", 6)]))
        self.assertIsNone(
            growth_change([("2026-12-01", float("nan")), ("2026-12-02", -1)])
        )
        self.assertIsNone(
            growth_change([("2026-12-01", 5), ("2026-12-02", 1)])["projected"]
        )
        self.assertEqual(
            growth_change(
                [
                    ("2026-11-01", 5),
                    ("2026-12-01T08:00:00", 6),
                    ("2026-12-01T09:00:00", 7),
                ]
            )["after"],
            7,
        )

    def test_display_rounds_floating_point_changes(self):
        with override("en"):
            section = growth_section(
                "weight", growth_change([("2026-11-01", 5), ("2026-11-30", 5.6)]), "kg"
            )
            self.assertIn("0.60 kg (12.0%)", section["paragraphs"][0])

    def test_percentile_excludes_current_and_handles_ties(self):
        self.assertIsNone(feeding_comparison([0, -1, float("inf")]))
        self.assertIsNone(feeding_comparison([60])["percentile"])
        self.assertEqual(feeding_comparison([60, 60, 60])["percentile"], 50)
        self.assertEqual(feeding_comparison([60, 30, 60, 90])["percentile"], 50)
        self.assertEqual(feeding_comparison([60, 90])["percentile"], 0)
        self.assertEqual(
            feeding_comparison([60] + [30] * 15 + [90])["percentile"], 93.75
        )
        self.assertEqual(feeding_comparison([60] * 30)["count"], 29)

    def test_localized_narratives_and_html_escaping(self):
        with override("en"):
            self.assertIn(
                "two valid", growth_section("weight", None, "kg")["paragraphs"][0]
            )
            self.assertIn("No completed", feeding_section(None)["paragraphs"][0])
            self.assertIn(
                "No earlier",
                feeding_section(feeding_comparison([60]), "2026-12-01")["paragraphs"][
                    1
                ],
            )
            for value, label in [
                (6, "Increase"),
                (4, "Decrease"),
                (5, "No change"),
                (1, "Decrease"),
            ]:
                section = growth_section(
                    "height",
                    growth_change([("2026-11-30", 5), ("2026-12-01", value)]),
                    "cm",
                )
                self.assertIn(label, section["paragraphs"][0])
                self.assertEqual(section["title"], "Height")
            for count in (1, 15):
                section = feeding_section(
                    feeding_comparison([60] * (count + 1)), "2026-12-01"
                )
                self.assertIn(str(count), section["paragraphs"][2])
        for values, expected in [
            ([60, 30], "above"),
            ([30, 60], "below"),
            ([60, 60], "within"),
        ]:
            with override("en"):
                self.assertIn(
                    expected,
                    feeding_section(feeding_comparison(values), "2026-12-01")[
                        "paragraphs"
                    ][1],
                )
        with override("pt-br"):
            self.assertIn(
                "Última mamada",
                feeding_section(feeding_comparison([60, 30]), "2026-12-01")[
                    "paragraphs"
                ][0],
            )
        self.assertEqual(insights_html([]), "")
        self.assertIn(
            "&lt;script&gt;",
            insights_html([dict(title="<script>", paragraphs=["a & b"])]),
        )

    def test_growth_query_normalizes_units_and_excludes_unknown(self):
        for kind, model, unit in [
            ("weight", "Weight", "kg"),
            ("height", "Height", "cm"),
        ]:
            rows = [
                NS(pk=i, date=date(2026, 11, i), unit=u, **{kind: value})
                for i, value, u in [(1, 5, unit), (2, 6, unit), (3, 100, "")]
            ]
            with (
                patch.object(queries.models, model) as mocked,
                patch.object(queries, "preferred_unit", return_value=unit),
            ):
                mocked.objects.filter.return_value.order_by.return_value = rows
                result = queries.growth_insight(NS(), "child", kind, NOW.date())
                mocked.objects.filter.assert_called_once_with(
                    child="child", date__lte=NOW.date()
                )
                self.assertEqual(result["kind"], kind)
                self.assertIn("6", result["paragraphs"][0])

    def test_breast_query_selects_prior_week_and_excludes_current(self):
        with (
            patch.object(queries.models, "Feeding") as model,
            patch.object(queries.timezone, "now", return_value=NOW),
        ):
            ordered = model.objects.filter.return_value.order_by.return_value
            current = NS(pk=7, start=NOW - timedelta(minutes=10), end=NOW)
            ordered.first.return_value = current
            ordered.filter.return_value.exclude.return_value = [
                NS(
                    start=NOW - timedelta(hours=1, minutes=5),
                    end=NOW - timedelta(hours=1),
                )
            ]
            result = queries.breast_insight("child", NOW.date())
            self.assertEqual(result["kind"], "feeding")
            model.objects.filter.return_value.order_by.assert_called_once_with(
                "-end", "-pk"
            )
            ordered.filter.assert_called_once_with(
                end__gte=NOW - timedelta(days=7), end__lte=NOW
            )
            ordered.filter.return_value.exclude.assert_called_once_with(pk=7)
            self.assertEqual(model.objects.filter.call_args.kwargs["end__lte"], NOW)
            ordered.first.return_value = None
            self.assertEqual(
                queries.breast_insight("child", NOW.date())["kind"], "feeding"
            )

    def test_weekly_outliers_quartiles_and_degenerate_samples(self):
        values = [1, 480, 540, 600, 660, 720, 780, 10000]
        result = feeding_comparison([600, *values])
        self.assertEqual(
            (result["sample_total"], result["count"], result["excluded_count"]),
            (8, 6, 2),
        )
        self.assertEqual(
            (result["median"], result["q1"], result["q3"]), (630, 555, 705)
        )
        self.assertAlmostEqual(result["percentile"], 100 * 2.5 / 6)
        for latest, percentile in [(1, 0), (10000, 100)]:
            result = feeding_comparison([latest, *values])
            self.assertEqual(result["seconds"], latest)
            self.assertEqual(result["percentile"], percentile)
            self.assertEqual(result["excluded_count"], 2)
        self.assertEqual(feeding_comparison([60, 1, 2, 10000])["excluded_count"], 0)
        self.assertEqual(
            feeding_comparison([60, 10, 10, 10, 10, 10000])["excluded_count"], 0
        )
        self.assertEqual(feeding_comparison([60, 10])["median"], 10)

    def test_service_permissions_date_cutoff_and_child_boundary(self):
        user = MagicMock(is_active=True)
        with (
            patch.object(queries, "access_expired", return_value=False),
            patch.object(
                queries.models.Child.objects, "get", return_value="child"
            ) as get,
            patch.object(
                queries, "growth_insight", return_value={"kind": "weight"}
            ) as growth,
            patch.object(queries, "breast_insight", return_value={"kind": "feeding"}),
            patch.object(queries, "bmi_insight", return_value={"kind": "bmi"}),
            patch.object(queries.timezone, "localdate", return_value=NOW.date()),
        ):
            self.assertEqual(len(queries.care_insights(user, 7, date(2027, 1, 1))), 4)
            self.assertEqual(growth.call_args.args[-1], NOW.date())
            get.assert_called_once_with(pk=7)
            user.has_perm.side_effect = lambda p: p == "core.view_child"
            self.assertEqual(queries.care_insights(user, 7), [])
            user.has_perm.return_value = False
            user.has_perm.side_effect = None
            with self.assertRaises(PermissionDenied):
                queries.care_insights(user, 7)
            user.is_active = False
            with self.assertRaises(PermissionDenied):
                queries.care_insights(user, 7)
        with patch.object(queries, "access_expired", return_value=True):
            user.is_active = True
            with self.assertRaises(PermissionDenied):
                queries.care_insights(user, 7)

    def test_endpoint_and_typed_schema(self):
        with patch.object(api, "care_insights", return_value=[]) as service:
            self.assertEqual(
                api.summary(NS(user="user"), 7, NOW.date()), {"sections": []}
            )
            service.assert_called_once_with("user", 7, NOW.date())
            for error, code in [
                (PermissionDenied(), 403),
                (api.Child.DoesNotExist(), 404),
            ]:
                service.side_effect = error
                with self.assertRaises(HttpError) as caught:
                    api.summary(NS(user="user"), 7)
                self.assertEqual(caught.exception.status_code, code)
        self.assertEqual(
            api.CareInsightsOutput(sections=[]).model_dump(), {"sections": []}
        )

    def test_pdf_snapshot_tracks_permissions_for_historical_analysis(self):
        from reports.pdf import queries as pdf
        from reports.pdf import render
        from reports.tests.test_pdf_unit import example
        from reports.pdf.domain import summarize

        sections = [
            dict(kind=kind, title=kind, paragraphs=["Historical analysis"])
            for kind in ("weight", "height", "feeding", "bmi")
        ]
        user = MagicMock()
        user.has_perm.return_value = False
        user.has_perms.return_value = False
        with (
            patch.object(pdf, "SOURCES", ()),
            patch.object(pdf, "append_snapshot"),
            patch.object(pdf, "care_insights", return_value=sections) as insights,
        ):
            data, permissions = pdf.snapshot(user, NS(pk=7), 7, NOW.date(), "UTC")
            self.assertEqual(data["insights"], sections)
            self.assertEqual(
                permissions,
                ["core.view_weight", "core.view_height", "core.view_feeding"],
            )
            insights.assert_called_once_with(
                user, 7, NOW.date(), duration_formatter=pdf.duration_label
            )
        data = example() | {"insights": sections}
        self.assertIn("Historical analysis", render.report_html(data, summarize(data)))
