"""Food catalog and per-food canonical storage through the real shared form."""

import json
from datetime import timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from core.models import Child, Food, FeedingFood
from core.forms import FeedingForm
from dashboard.read_model import record_data


class FoodCatalogIntegrationTests(TestCase):
    def test_foods_are_reused_and_each_portion_keeps_its_dimension(self):
        user = get_user_model().objects.create_superuser(
            "food-preview", "food@example.test", "test-only"
        )
        child = Child.objects.create(first_name="Preview", birth_date="2020-01-01")
        end = timezone.now() - timedelta(hours=2)
        data = {
            "child": child.pk,
            "start": end - timedelta(minutes=10),
            "end": end,
            "type": "solid food",
            "method": "parent fed",
            "food_entries": json.dumps(
                [
                    {"name": "Maçã", "amount": "80", "unit": "g", "rating": 5},
                    {"name": "Iogurte", "amount": "120", "unit": "ml"},
                ]
            ),
        }
        form = FeedingForm(data, user=user)
        self.assertTrue(form.is_valid(), form.errors)
        row = form.save()
        self.assertEqual(Food.objects.count(), 2)
        portions = list(row.food_portions.select_related("food"))
        self.assertEqual((portions[0].amount, portions[0].amount_kind), (80, "weight"))
        self.assertEqual(portions[0].rating, 5)
        self.assertAlmostEqual(portions[1].amount, 0.12)
        self.assertEqual(portions[1].amount_kind, "volume")
        projected = record_data(row, "feedings", "start", "feeding", user=user)
        self.assertIn("Maçã: 80.0 g", str(projected["details"]))
        edit = FeedingForm(instance=row, user=user)
        self.assertEqual(json.loads(edit.initial["food_entries"])[1]["amount"], 120)
        data["start"] = end + timedelta(minutes=20)
        data["end"] = end + timedelta(minutes=30)
        data["food_entries"] = json.dumps(
            [{"name": "  MAÇÃ ", "amount": ".1", "unit": "kg"}]
        )
        form = FeedingForm(data, user=user)
        self.assertTrue(form.is_valid(), form.errors)
        second = form.save()
        self.assertEqual(Food.objects.count(), 2)
        self.assertEqual(second.food_portions.get().amount, 100)
        self.assertEqual(FeedingFood.objects.count(), 3)
        from core.food_queries import catalog_for_child

        self.assertEqual(catalog_for_child(child.pk)[1], ["Maçã", "Iogurte"])
        self.assertEqual(catalog_for_child(None)[1], [])
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError), transaction.atomic():
            FeedingFood.objects.filter(pk=portions[0].pk).update(rating=6)
        portions[0].refresh_from_db()
        self.assertEqual(portions[0].rating, 5)
