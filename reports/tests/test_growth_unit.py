"""WHO growth units with filesystem and persistence boundaries replaced."""

from datetime import date, timedelta
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch, mock_open
from django.test import SimpleTestCase
from django.core.exceptions import PermissionDenied
from reports import growth, references
from reports.pdf import render, domain
from reports.tests.test_pdf_unit import example
from api_v2.pdf_reports import growth_chart


class GrowthTests(SimpleTestCase):
    def child(self, **values):
        return NS(birth_date=date(2026, 11, 1), due_date=None, sex="girl", **values)

    def test_bundled_rows_and_models(self):
        with patch(
            "pathlib.Path.open",
            mock_open(read_data="Age,P3,P15,P50,P85,P97\n0,1,2,3,4,5\n"),
        ):
            self.assertEqual(references.head_reference("boy")[0]["P50"], 3)
            self.assertEqual(growth.reference_rows("bmi", "girl")[0]["age"], 0)
            self.assertEqual(
                growth.reference_rows("head-circumference", "boy")[0]["P97"], 5
            )
        self.assertEqual(growth.reference_rows("weight", ""), [])
        for kind in ("weight", "height"):
            model = getattr(growth.models, kind.title() + "Percentile")
            row = NS(
                age_in_days=timedelta(days=7),
                **{f"p{p}_{kind}": p for p in (3, 15, 50, 85, 97)},
            )
            with patch.object(model, "objects") as manager:
                manager.filter.return_value.order_by.return_value = [row]
                self.assertEqual(growth.reference_rows(kind, "girl")[0]["P50"], 50)

    def test_curves_bounds_units_and_corrected_age(self):
        row = {"age": 0, **{f"P{p}": float(p) for p in (3, 15, 50, 85, 97)}}
        child = self.child()
        with patch.object(growth, "reference_rows", return_value=[row]):
            curves = growth.curves(
                child, "weight", date(2026, 11, 1), date(2026, 11, 30), "g"
            )
            self.assertEqual(curves[2]["y"], [50000])
            self.assertEqual(
                growth.curves(
                    child, "bmi", date(2026, 11, 2), date(2026, 11, 30), "kg/m²"
                ),
                [],
            )
            child.due_date = date(2026, 11, 5)
            curves = growth.curves(
                child, "bmi", date(2026, 11, 1), date(2026, 11, 30), "kg/m²"
            )
            self.assertEqual(curves[2]["x"], ["2026-11-05"])
            self.assertEqual(curves[2]["y"], [50])
            child.birth_date = None
            self.assertEqual(
                growth.curves(
                    child, "bmi", date(2026, 11, 1), date(2026, 11, 30), "kg/m²"
                ),
                [],
            )

    def test_permission_checked_charts(self):
        user = MagicMock(is_active=True)
        user.has_perms.return_value = False
        with patch("reports.pdf.queries.access_expired", return_value=False):
            with self.assertRaises(PermissionDenied):
                growth.chart(user, 1, "bmi")
        with (
            patch("reports.pdf.queries.authorize") as auth,
            patch.object(growth.models.Child, "objects") as children,
            patch.object(growth, "estimates") as estimates,
            patch.object(growth, "curves", return_value=[]),
            patch.object(growth, "preferred_unit", return_value="cm"),
            patch.object(growth.models.Height, "objects") as heights,
        ):
            children.get.return_value = self.child()
            estimates.return_value = [{"at": "2026-11-05", "value": 16}]
            result = growth.chart(user, 1, "bmi")
            self.assertEqual(result["data"][0]["y"], [16])
            auth.assert_called_with(user, ["core.view_weight", "core.view_height"])
            estimates.return_value = []
            self.assertEqual(growth.chart(user, 1, "bmi")["data"], [])
            children.get.return_value.sex = ""
            heights.filter.return_value = []
            self.assertTrue(growth.chart(user, 1, "height")["reference_missing"])
            auth.assert_called_with(user, ["core.view_height"])
        with patch.object(growth, "chart", return_value={"data": []}) as chart:
            self.assertEqual(growth_chart(NS(user=user), 1, "bmi"), {"data": []})
            chart.assert_called_once_with(user, 1, "bmi")

    def test_pdf_reference_lines_and_single_observation(self):
        data = example()
        data["records"] = [
            dict(
                kind="Estimated BMI",
                day=data["end"],
                hour=0,
                value=None,
                unit="",
                measurement=16,
                measurement_unit="kg/m²",
                detail="",
            )
        ]
        data["growth"] = {
            "Estimated BMI": [
                {"name": "P50", "x": [data["start"], data["end"]], "y": [15, 16]}
            ]
        }
        data["reference_sex"] = "girl"
        data["corrected_age"] = True
        html = render.report_html(data, domain.summarize(data))
        self.assertIn("polyline", html)
        self.assertIn("P3, P15, P50, P85, P97", html)
        self.assertIn("corrected age", html)
        data["reference_sex"] = "boy"
        self.assertIn("boys", render.report_html(data, domain.summarize(data)))
        data["growth"]["Estimated BMI"] = []
        data["reference_sex"] = ""
        self.assertIn(
            "Choose boy or girl", render.report_html(data, domain.summarize(data))
        )
