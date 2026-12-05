"""Deterministic BMI cards with persistence and reference data replaced by fakes."""

from datetime import date, timedelta
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from django.test import SimpleTestCase
from django.utils.translation import override
from reports import bmi_care_insights as cards
from reports.measurements import bmi_observations
from reports.tests.test_bmi_window_unit import reading, DAY


class BmiCareTests(SimpleTestCase):
    def test_sources_preserve_chart_math_units_and_date_pairing(self):
        weight = reading("weight", 4000, unit="g")
        height = reading("height", 50 / 2.54, offset=5, unit="in")
        rows = bmi_observations([weight], [height])
        self.assertEqual([row["value"] for row in rows], [16, 16])
        self.assertEqual(rows[-1]["weight"], 4)
        self.assertAlmostEqual(rows[-1]["height"], 50)
        self.assertEqual(rows[-1]["weight_at"], DAY.isoformat())
        self.assertEqual(rows[-1]["height_at"], (DAY + timedelta(days=5)).isoformat())
        self.assertEqual(rows[-1]["days_apart"], 5)

    def test_card_sources_empty_data_cutoff_and_preferred_units(self):
        child = NS(birth_date=DAY, due_date=None, sex="boy")
        with (
            patch.object(cards.models, "Weight") as weights,
            patch.object(cards.models, "Height") as heights,
            patch.object(
                cards, "bundled_reference", return_value=[dict(age=0, P3=12, P97=20)]
            ),
            patch.object(
                cards,
                "preferred_unit",
                side_effect=lambda user, quantity: (
                    "g" if quantity == "weight" else "in"
                ),
            ),
            override("en"),
        ):
            weights.objects.filter.return_value = [reading("weight", 4)]
            heights.objects.filter.return_value = [reading("height", 50)]
            section = cards.bmi_insight(Mock(), child, DAY)
            weights.objects.filter.assert_called_once_with(child=child, date__lte=DAY)
            heights.objects.filter.assert_called_once_with(child=child, date__lte=DAY)
            self.assertEqual(section["metrics"][0]["value"], "16.00 kg/m²")
            self.assertIn("g", section["metrics"][1]["value"])
            self.assertIn("in", section["metrics"][2]["value"])
            self.assertEqual(section["comparison"]["status"], "within")
            self.assertIn("not a WHO recommendation", section["paragraphs"][1])
            self.assertIn("0 calendar", section["paragraphs"][2])
            heights.objects.filter.return_value = []
            empty = cards.bmi_insight(Mock(), child, DAY)
            self.assertEqual(empty["metrics"], [])
            self.assertIn("five days", empty["paragraphs"][0])
            self.assertEqual(empty["comparison"]["status"], "unavailable")

    def test_who_age_sex_missing_rows_bounds_and_posture(self):
        child = NS(birth_date=DAY, due_date=None, sex="boy")
        with (
            patch.object(
                cards,
                "bundled_reference",
                return_value=[dict(age=0, P3=12, P97=20), dict(age=731, P3=12, P97=20)],
            ) as table,
            override("en"),
        ):
            for value, status in [
                (11, "below"),
                (12, "within"),
                (20, "within"),
                (21, "above"),
            ]:
                result = cards.bmi_reference(
                    child, dict(at=DAY.isoformat(), value=value)
                )
                self.assertEqual(result["status"], status)
                self.assertEqual(
                    result["source_url"],
                    "https://www.who.int/toolkits/child-growth-standards/standards/body-mass-index-for-age-bmi-for-age",
                )
                self.assertIn("recumbent", result["description"])
            result = cards.bmi_reference(
                child, dict(at=(DAY + timedelta(days=731)).isoformat(), value=16)
            )
            self.assertIn("standing", result["description"])
            child.sex = "girl"
            child.due_date = DAY + timedelta(days=30)
            result = cards.bmi_reference(
                child, dict(at=child.due_date.isoformat(), value=16)
            )
            self.assertIn("Corrected age", result["description"])
            table.assert_called_with("bmi", "girl")
            table.return_value = []
            self.assertEqual(
                cards.bmi_reference(
                    child, dict(at=child.due_date.isoformat(), value=16)
                )["status"],
                "unavailable",
            )
            for at in [DAY - timedelta(days=1), DAY + timedelta(days=2000)]:
                self.assertEqual(
                    cards.bmi_reference(child, dict(at=at.isoformat(), value=16))[
                        "status"
                    ],
                    "unavailable",
                )
            child.sex = ""
            self.assertEqual(
                cards.bmi_reference(child, dict(at=DAY.isoformat(), value=16))[
                    "status"
                ],
                "unavailable",
            )
            child.birth_date = None
            self.assertEqual(cards.bmi_reference(child, None)["status"], "unavailable")
