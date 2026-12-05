"""Unit contracts for feeding quantities without persistence."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from django.test import SimpleTestCase
from core.models import Feeding
from core.forms import FeedingForm, BottleFeedingForm
from api.serializers import FeedingSerializer
from reports.feeding_units import feeding_amounts


class FeedingUnitTests(SimpleTestCase):
    def record(self, amount=100, unit="volume", method="bottle", pk=1):
        end = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
        return Feeding(
            pk=pk,
            start=end - timedelta(minutes=15),
            end=end,
            amount=amount,
            amount_kind=unit,
            method=method,
            type="formula",
        )

    def test_units_are_available_in_shared_forms_and_api(self):
        for form in (FeedingForm, BottleFeedingForm):
            self.assertIn("amount_kind", form.base_fields)
        field = Feeding._meta.get_field("amount_kind")
        self.assertEqual(set(dict(field.choices)), {"", "volume", "weight"})
        self.assertIn("amount_kind", FeedingSerializer.Meta.fields)
        self.assertEqual(
            self.record(unit="").get_amount_kind_display(), "Unit not specified"
        )

    def test_amounts_keep_units_separate_and_exclude_breastfeeding(self):
        rows = [
            self.record(),
            self.record(50, pk=2),
            self.record(0.2, "weight", pk=3),
            self.record(80, "", pk=4),
            self.record(500, method="left breast", pk=5),
            self.record(None, pk=6),
        ]
        chart = feeding_amounts(rows)
        by_unit = {item["name"]: item for item in chart["data"]}
        self.assertEqual(by_unit["Formula (mL)"]["y"], [150000])
        self.assertEqual(by_unit["Formula (g)"]["y"], [0.2])
        self.assertEqual(by_unit["Formula (Unit not specified)"]["y"], [80])
        self.assertEqual(len({item["yaxis"] for item in chart["data"]}), 3)
        self.assertEqual(len(feeding_amounts(rows, occurrence=True)["data"]), 4)
        self.assertEqual(feeding_amounts([])["data"], [])

    @patch(
        "reports.graphs.feeding_amounts.utils.split_graph_output",
        return_value=("html", "js"),
    )
    @patch("reports.graphs.feeding_amounts.plotly.plot", return_value="html")
    def test_classic_chart_uses_same_units(self, plot, split):
        from reports.graphs.feeding_amounts import feeding_amounts as graph

        self.assertEqual(graph([self.record()]), ("html", "js"))
        self.assertEqual(graph([self.record()], as_figure=True).data[0].y, (100000,))


class CanonicalFeedingTests(SimpleTestCase):
    def test_conversions_preferences_and_invalid_values(self):
        from types import SimpleNamespace
        from core.feeding_quantities import convert, preferred_unit

        for kind, source, value, canonical, expected in [
            ("volume", "ml", 120, "l", 0.12),
            ("volume", "l", 0.5, "l", 0.5),
            ("volume", "fl_oz", 1, "l", 0.0295735295625),
            ("weight", "kg", 0.2, "g", 200),
            ("weight", "oz", 1, "g", 28.349523125),
            ("weight", "g", 80, "g", 80),
        ]:
            self.assertAlmostEqual(convert(value, kind, source, canonical), expected)
            self.assertAlmostEqual(convert(expected, kind, canonical, source), value)
        for value in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                convert(value, "volume", "ml", "l")
        self.assertEqual(preferred_unit(None, "volume"), "ml")
        self.assertEqual(
            preferred_unit(
                SimpleNamespace(settings=SimpleNamespace(feeding_volume_unit="kg")),
                "volume",
            ),
            "ml",
        )
        self.assertEqual(
            preferred_unit(
                SimpleNamespace(settings=SimpleNamespace(feeding_volume_unit="l")),
                "volume",
            ),
            "l",
        )

    def test_form_converts_profile_input_and_preserves_unknown_legacy(self):
        from types import SimpleNamespace
        from django import forms
        from core.feeding_quantity_forms import FeedingQuantityFields

        class Boundary(forms.Form):
            amount = forms.FloatField(required=False)
            amount_kind = forms.ChoiceField(
                required=False,
                choices=[("", "Unknown"), ("volume", "Volume"), ("weight", "Weight")],
            )
            method = forms.CharField(required=False)
            type = forms.CharField(required=False)

            def __init__(self, *args, **kwargs):
                self.user = kwargs.pop("user", None)
                self.instance = kwargs.pop(
                    "instance",
                    SimpleNamespace(
                        pk=None, amount=None, amount_kind="", method="bottle"
                    ),
                )
                super().__init__(*args, **kwargs)

        class Form(FeedingQuantityFields, Boundary):
            pass

        class BottleForm(Form):
            method = None
            type = forms.ChoiceField(
                choices=[
                    ("breast milk", "Milk"),
                    ("formula", "Formula"),
                    ("fortified breast milk", "Fortified"),
                    ("solid food", "Food"),
                ]
            )

        self.assertEqual(
            [key for key, label in BottleForm().fields["type"].choices],
            ["formula", "fortified breast milk"],
        )
        self.assertFalse(
            Form({"type": "solid food", "method": "left breast"}).is_valid()
        )

        self.assertEqual(
            [key for key, label in Form().fields["amount_unit"].choices],
            ["ml", "l", "g", "kg"],
        )
        imperial = SimpleNamespace(
            settings=SimpleNamespace(
                feeding_volume_unit="fl_oz", feeding_weight_unit="oz"
            )
        )
        self.assertEqual(
            [key for key, label in Form(user=imperial).fields["amount_unit"].choices],
            ["fl_oz", "oz"],
        )
        legacy = SimpleNamespace(pk=1, amount=5, amount_kind="", method="bottle")
        self.assertEqual(Form(instance=legacy).initial["amount_unit"], "")
        form = Form({"amount": "120", "amount_unit": "ml"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertAlmostEqual(form.cleaned_data["amount"], 0.12)
        user = SimpleNamespace(settings=SimpleNamespace(feeding_weight_unit="kg"))
        form = Form(
            {
                "amount": ".2",
                "amount_unit": "kg",
                "type": "solid food",
                "method": "parent fed",
            },
            user=user,
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["amount"], 200)
        self.assertFalse(Form({"amount": "5", "amount_unit": ""}).is_valid())
        self.assertFalse(
            Form({"amount": "5", "amount_unit": "g", "type": "formula"}).is_valid()
        )
        self.assertTrue(Form({"amount": "5"}).is_valid())
        self.assertFalse(Form({"amount": "-1", "amount_unit": "ml"}).is_valid())
        form = Form(
            {"amount": "invalid", "amount_kind": "invalid", "method": "left breast"}
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.cleaned_data["amount"])
        self.assertEqual(form.cleaned_data["amount_kind"], "")
        instance = SimpleNamespace(
            pk=1, amount=0.12, amount_kind="volume", method="bottle"
        )
        self.assertEqual(Form(instance=instance).initial["amount"], 120)
        self.assertTrue(
            Form({"amount": "5", "amount_unit": ""}, instance=instance).is_valid()
        )

    def test_display_uses_profile_without_inventing_legacy_units(self):
        from types import SimpleNamespace
        from core.feeding_quantity_display import amount_display

        self.assertEqual(
            amount_display(SimpleNamespace(amount=0.12, amount_kind="volume")),
            "120.0 mL",
        )
        self.assertEqual(
            amount_display(SimpleNamespace(amount=80, amount_kind="")),
            "80 Unit not specified",
        )
