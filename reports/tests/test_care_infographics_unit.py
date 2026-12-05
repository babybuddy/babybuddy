"""Deterministic infographic rules with reference persistence mocked."""

from datetime import date, timedelta
from types import SimpleNamespace as NS
from unittest.mock import patch
from django.test import SimpleTestCase
from django.utils.translation import override
from reports.care_analysis import growth_change, feeding_comparison
from reports.care_infographics import (
    band_position,
    growth_metrics,
    feeding_visual,
    who_comparison,
)
from reports.who_comparison_queries import comparison
from reports.pdf.care_insights import insights_html
from api_v2.care_insights import InsightOutput


class InfographicTests(SimpleTestCase):
    def test_compiled_weight_estimate_translation(self):
        points = [("2026-11-27", 3.2), ("2026-12-03", 3.45)]
        for language in ("pt", "pt-br"):
            with override(language):
                metrics = growth_metrics(
                    points, growth_change(points), "kg", date(2026, 12, 5)
                )
            self.assertEqual(metrics[1]["label"], "Peso estimado")
            self.assertEqual(metrics[1]["value"], "3,53 kg")

    def test_current_weight_estimate_is_separate_from_latest_measurement(self):
        points = [("2026-11-27", 3.2), ("2026-12-03", 3.45)]
        with override("en"):
            metrics = growth_metrics(
                points, growth_change(points), "kg", estimated_on=date(2026, 12, 5)
            )
        self.assertEqual(metrics[0]["label"], "Latest measurement")
        self.assertEqual(metrics[0]["value"], "3.45 kg")
        self.assertEqual(metrics[1]["label"], "Estimated weight")
        self.assertEqual(metrics[1]["value"], "3.53 kg")
        self.assertNotEqual(metrics[0]["detail"], metrics[1]["detail"])
        self.assertEqual(
            len(growth_metrics(points[-1:], None, "kg", date(2026, 12, 5))), 1
        )

    def test_reference_boundaries_and_position(self):
        for value, status, position in [
            (0, "below", 0),
            (3, "within", 20),
            (5, "within", 50),
            (7, "within", 80),
            (20, "above", 100),
        ]:
            with override("en"):
                result = who_comparison(
                    "weight", value, (3, 7, "kg"), 100, False, "boy"
                )
            self.assertEqual((result["status"], result["position"]), (status, position))
            self.assertIn("not a diagnosis", result["description"])
            self.assertIn("does not assess overweight", result["description"])
        self.assertEqual(band_position(4, 3, 5), 50)
        for age, expected in [(730, "recumbent"), (731, "standing")]:
            with override("en"):
                result = who_comparison("height", 80, (70, 90, "cm"), age, True, "girl")
            self.assertIn(expected, result["description"])
            self.assertIn("Corrected age", result["description"])
            self.assertIn("Girls", result["description"])

    def test_metrics_changes_estimates_missing_and_same_timestamp(self):
        self.assertEqual(growth_metrics([], None, "kg"), [])
        for value, label in [
            (6, "Increase"),
            (4, "Decrease"),
            (5, "No change"),
            (1, "Decrease"),
        ]:
            points = [("2026-11-01", 5), ("2026-11-02", value)]
            with override("en"):
                metrics = growth_metrics(points, growth_change(points), "kg")
            self.assertEqual(metrics[1]["label"], label)
            self.assertEqual(len(metrics), 3 if value >= 5 else 2)
        metrics = growth_metrics([("2026-11-01", 6), ("2026-11-01", 5)], None, "kg")
        self.assertEqual(len(metrics), 1)
        self.assertIn("5", metrics[0]["value"])

    def test_feeding_visual_has_personal_reference_only(self):
        self.assertEqual(feeding_visual(None, None), ([], None))
        metrics, band = feeding_visual(feeding_comparison([60]), "2026-11-01")
        self.assertEqual(len(metrics), 1)
        self.assertIsNone(band)
        for count in [1, 15]:
            with override("en"):
                metrics, band = feeding_visual(
                    feeding_comparison([60] * (count + 1)), "2026-11-01"
                )
            self.assertIn(str(count), metrics[2]["detail"])
            self.assertIsNone(band["position"])
            self.assertEqual(band["status"], "history-band")
            self.assertIn("not a WHO reference", band["description"])

    def test_reference_query_missing_profile_dates_rows_and_units(self):
        child = NS(birth_date=date(2026, 1, 1), due_date=None, sex="boy")
        for model, kind, unit, lower in [
            ("WeightPercentile", "weight", "g", 3000),
            ("HeightPercentile", "height", "in", 3 / 2.54),
        ]:
            with patch("reports.who_comparison_queries.models." + model) as mocked:
                mocked.objects.filter.return_value.first.return_value = NS(
                    **{f"p3_{kind}": 3, f"p97_{kind}": 7}
                )
                result = comparison(child, kind, ("2026-01-11", lower), unit)
                mocked.objects.filter.assert_called_once_with(
                    sex="boy", age_in_days=timedelta(days=10)
                )
                self.assertAlmostEqual(result["position"], 20)
                self.assertIn(unit, result["lower"])
                mocked.objects.filter.return_value.first.return_value = None
                self.assertEqual(
                    comparison(child, kind, ("2026-01-11", 5), unit)["status"],
                    "unavailable",
                )
        for latest, profile in [
            (None, child),
            (("2026-01-01", 5), NS()),
            (("2026-01-01", 5), NS(birth_date=child.birth_date, sex="unknown")),
            (("2025-12-31", 5), child),
            (("2032-01-01", 5), child),
        ]:
            result = comparison(profile, "weight", latest, "kg")
            self.assertEqual(result["status"], "unavailable")
            self.assertIsNone(result["position"])
            self.assertTrue(result["description"])
        child.due_date = date(2026, 1, 11)
        with patch("reports.who_comparison_queries.models.WeightPercentile") as model:
            model.objects.filter.return_value.first.return_value = NS(
                p3_weight=3, p97_weight=7
            )
            result = comparison(child, "weight", ("2026-01-11", 5), "kg")
            model.objects.filter.assert_called_once_with(
                sex="boy", age_in_days=timedelta(0)
            )
            self.assertEqual(result["status"], "within")

    def test_pdf_schema_and_localization(self):
        with override("pt-br"):
            band = who_comparison("weight", 5, (3, 7, "kg"), 100, False, "girl")
            self.assertIn("Dentro da faixa", band["label"])
            self.assertIn("OMS", band["title"])
        section = dict(
            kind="weight",
            title="<weight>",
            paragraphs=["<script>"],
            metrics=[dict(label="<label>", value="5 kg", detail="date")],
            comparison=band,
            details_label="Details",
        )
        self.assertEqual(InsightOutput(**section).model_dump(), section)
        html = insights_html([section])
        self.assertIn("&lt;weight&gt;", html)
        self.assertIn("&lt;label&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertIn("P97", html)
        section["comparison"] = feeding_visual(
            feeding_comparison([60, 60]), "2026-01-01"
        )[1]
        self.assertNotIn("<svg", insights_html([section]))
        section["comparison"] = who_comparison(
            "weight", None, None, None, False, "", "Unavailable"
        )
        self.assertNotIn("<svg", insights_html([section]))
        legacy = InsightOutput(
            kind="height", title="Height", paragraphs=["Legacy"]
        ).model_dump()
        self.assertEqual(legacy["metrics"], [])
        self.assertIn("Legacy", insights_html([legacy]))
