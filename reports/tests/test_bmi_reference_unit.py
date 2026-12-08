"""BMI reference behavior with source data isolated."""

from datetime import date
from types import SimpleNamespace as NS
from unittest.mock import patch
from django.test import SimpleTestCase
from reports.bmi_reference import add_reference
from reports.insights import bmi


class BMIReferenceTests(SimpleTestCase):
    def test_reference_modes_preserve_measurements_and_profile(self):
        for mode, profile_sex, expected in [
            ("auto", "girl", "girl"),
            ("boy", "girl", "boy"),
            ("girl", "boy", "girl"),
            ("off", "girl", ""),
            ("auto", "", ""),
        ]:
            child = NS(sex=profile_sex, birth_date=date(2026, 1, 1), due_date=None)
            figure = bmi([NS(date=date(2026, 2, 1), pk=1, bmi=14)], [], [])
            original = figure["data"][0].copy()
            with patch(
                "reports.bmi_reference.curves",
                return_value=[{"name": "P50", "x": ["2026-02-01"], "y": [15]}],
            ) as curves:
                result = add_reference(figure, child, mode)
            self.assertEqual(result["reference_sex"], expected)
            self.assertEqual(
                result["reference_missing"], mode == "auto" and not expected
            )
            self.assertEqual(result["data"][0], original)
            self.assertEqual(child.sex, profile_sex)
            self.assertEqual(curves.call_count, int(bool(expected)))
            if expected:
                self.assertEqual(curves.call_args.args[0].sex, expected)
                self.assertEqual(
                    curves.call_args.args[2:4], (date(2026, 1, 17), date(2026, 2, 16))
                )

    def test_empty_multiple_dates_and_corrected_age(self):
        child = NS(sex="boy", birth_date=date(2026, 1, 1), due_date=date(2026, 1, 10))
        with patch("reports.bmi_reference.curves", return_value=[]) as curves:
            result = add_reference(bmi([], [], []), child, "auto")
            self.assertEqual(result["data"], [])
            curves.assert_not_called()
        for refs in ([], [{"name": "P50", "x": [], "y": []}]):
            figure = bmi(
                [NS(date=date(2026, 2, d), pk=d, bmi=14) for d in (1, 3)], [], []
            )
            with patch("reports.bmi_reference.curves", return_value=refs) as curves:
                result = add_reference(figure, child, "auto")
            self.assertEqual(
                curves.call_args.args[2:4], (date(2026, 2, 1), date(2026, 2, 3))
            )
            self.assertEqual(
                "corrected age" in result["layout"]["title"]["text"], bool(refs)
            )
