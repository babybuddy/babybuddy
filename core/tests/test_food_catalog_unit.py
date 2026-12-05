"""Food naming and canonical portions without database access."""

import json
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from django import forms
from django.test import SimpleTestCase
from core.food_catalog import normalize_food
from core.food_portions import parse_portions
from core.food_forms import FoodFields
from core.food_display import food_details


class FoodCatalogTests(SimpleTestCase):
    def test_names_and_quantities_are_normalized(self):
        self.assertEqual(
            normalize_food("  Maçã   verde "), ("Maçã verde", "maçã verde")
        )
        rows = parse_portions(
            json.dumps(
                [
                    {"name": "Apple", "amount": "80", "unit": "g"},
                    {"name": "Yogurt", "amount": "120", "unit": "ml"},
                    {"name": "Pear", "amount": "", "unit": "g"},
                ]
            )
        )
        self.assertEqual(rows[0]["amount"], 80)
        self.assertAlmostEqual(rows[1]["amount"], 0.12)
        self.assertEqual(rows[1]["amount_kind"], "volume")
        self.assertIsNone(rows[2]["amount"])
        self.assertEqual(parse_portions(""), [])
        for value in [
            "bad",
            "{}",
            "[null]",
            json.dumps([{"name": ""}]),
            json.dumps([{"name": "x" * 121}]),
            json.dumps([{"name": "Apple"}, {"name": " apple "}]),
            json.dumps([{"name": "A", "amount": -1, "unit": "g"}]),
            json.dumps([{"name": "A", "amount": True, "unit": "g"}]),
            json.dumps([{"name": "A", "amount": 1, "unit": "bad"}]),
            json.dumps([{"name": "A"}] * 51),
        ]:
            with self.assertRaises(ValueError):
                parse_portions(value)

    def test_optional_rating_accepts_only_integers_one_through_five(self):
        from core.food_models import Food

        self.assertEqual(str(Food(name="Apple")), "Apple")
        for rating in [None, 1, 2, 3, 4, 5]:
            self.assertEqual(
                parse_portions(json.dumps([{"name": "Apple", "rating": rating}]))[0][
                    "rating"
                ],
                rating,
            )
        for rating in [0, 6, -1, True, 1.5, "5"]:
            with self.assertRaises(ValueError):
                parse_portions(json.dumps([{"name": "Apple", "rating": rating}]))

    def test_reports_sum_portions_without_mixing_mass_and_volume(self):
        from datetime import datetime, timezone
        from reports.feeding_units import feeding_amounts

        row = NS(
            pk=1,
            end=datetime(2026, 11, 30, tzinfo=timezone.utc),
            method="parent fed",
            type="solid food",
            amount=None,
            food_portions=Mock(),
        )
        row.food_portions.select_related.return_value = [
            NS(food=NS(name="Apple"), amount=80, amount_kind="weight"),
            NS(food=NS(name="Yogurt"), amount=0.12, amount_kind="volume"),
        ]
        chart = feeding_amounts([row])
        self.assertEqual(
            {trace["name"]: trace["y"] for trace in chart["data"]},
            {"Apple (g)": [80], "Yogurt (mL)": [120]},
        )

    @patch("core.food_forms.catalog_for_child", return_value=(["Apple"], ["Apple"]))
    def test_form_projection_and_editing(self, catalog):
        class Boundary(forms.Form):
            def __init__(self, *args, **kwargs):
                self.user = kwargs.pop("user", None)
                self.instance = kwargs.pop("instance", NS(pk=None))
                super().__init__(*args, **kwargs)

            def _save_m2m(self):
                pass

        class Form(FoodFields, Boundary):
            pass

        field = Form().fields["food_entries"]
        self.assertEqual(field.food_suggestions, ["Apple"])
        self.assertEqual(
            [key for key, label in field.food_units], ["ml", "l", "g", "kg"]
        )
        imperial = NS(
            settings=NS(feeding_volume_unit="fl_oz", feeding_weight_unit="oz")
        )
        self.assertEqual(
            [
                key
                for key, label in Form(user=imperial).fields["food_entries"].food_units
            ],
            ["fl_oz", "oz"],
        )
        instance = NS(pk=1, food_portions=Mock(), type="solid food")
        instance.food_portions.select_related.return_value = [
            NS(food=NS(name="Yogurt"), amount=0.12, amount_kind="volume", rating=4),
            NS(food=NS(name="Pear"), amount=None, amount_kind="", rating=None),
        ]
        self.assertEqual(
            json.loads(Form(instance=instance).initial["food_entries"])[0]["amount"],
            120,
        )
        form = Form({"food_entries": "bad"})
        self.assertFalse(form.is_valid())
        form = Form({"food_entries": "[]"})
        self.assertTrue(form.is_valid())
        with (
            patch("core.food_forms.Food.objects.get_or_create") as create,
            patch("core.food_forms.FeedingFood.objects.create") as portion,
        ):
            create.return_value = (NS(pk=1), True)
            form = Form(
                {
                    "food_entries": json.dumps(
                        [{"name": "Apple", "amount": 80, "unit": "g"}]
                    )
                },
                instance=instance,
            )
            self.assertTrue(form.is_valid())
            form._save_m2m()
            create.assert_called_once_with(
                normalized_name="apple", defaults={"name": "Apple"}
            )
            self.assertEqual(portion.call_args.kwargs["amount"], 80)
            instance.type = "formula"
            form._save_m2m()
            self.assertEqual(portion.call_count, 1)
            Form({}, instance=instance)._save_m2m()
        self.assertEqual(
            food_details(instance), ["Yogurt: 120.0 mL · Rating: 4/5", "Pear"]
        )


class FoodRankingTests(SimpleTestCase):
    def test_usage_has_more_weight_and_quick_access_is_limited(self):
        from core.food_ranking import favorite_foods

        rows = [
            {"name": "Often", "uses": 3, "rating": 1},
            {"name": "Favorite", "uses": 1, "rating": 5},
            {"name": "Never", "uses": 0, "rating": 5},
        ]
        self.assertEqual(favorite_foods(rows), ["Often", "Favorite"])
        self.assertEqual(favorite_foods([]), [])
        self.assertEqual(
            favorite_foods(
                [{"name": str(i), "uses": 1, "rating": None} for i in range(8)]
            ),
            ["0", "1", "2", "3", "4"],
        )

    @patch("core.food_queries.Food.objects.annotate")
    def test_catalog_aggregates_only_selected_child(self, annotate):
        from django.db.models import Q
        from core.food_queries import catalog_for_child

        annotate.return_value.order_by.return_value = [
            NS(name="Apple", uses=3, rating=4),
            NS(name="Pear", uses=0, rating=None),
        ]
        self.assertEqual(catalog_for_child(12), (["Apple", "Pear"], ["Apple"]))
        self.assertEqual(
            annotate.call_args.kwargs["uses"].filter,
            Q(feedingfood__feeding__child_id=12),
        )
        self.assertEqual(
            annotate.call_args.kwargs["rating"].filter,
            Q(feedingfood__feeding__child_id=12),
        )
