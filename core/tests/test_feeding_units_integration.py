"""Database verification of canonical feeding storage and legacy preservation."""

from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from core.models import Child, Feeding
from core.forms import FeedingForm


class FeedingQuantityIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "feeding-units", "unit@example.test", "test-only"
        )
        self.child = Child.objects.create(first_name="Preview", birth_date="2020-01-01")
        self.end = timezone.now() - timedelta(hours=1)

    def test_form_stores_dimension_and_canonical_amount_only(self):
        for index, (unit, value, kind, expected) in enumerate(
            [
                ("ml", "120", "volume", 0.12),
                ("l", "0.5", "volume", 0.5),
                ("g", "80", "weight", 80),
                ("kg", "0.2", "weight", 200),
            ]
        ):
            end = self.end - timedelta(hours=index)
            form = FeedingForm(
                {
                    "child": self.child.pk,
                    "start": end - timedelta(minutes=10),
                    "end": end,
                    "type": "formula" if kind == "volume" else "solid food",
                    "method": "bottle" if kind == "volume" else "parent fed",
                    "amount": value,
                    "amount_unit": unit,
                },
                user=self.user,
            )
            self.assertTrue(form.is_valid(), form.errors)
            row = form.save()
            row.refresh_from_db()
            self.assertAlmostEqual(row.amount, expected)
            self.assertEqual(row.amount_kind, kind)
            self.assertNotIn("amount_unit", [field.name for field in row._meta.fields])
            edited = FeedingForm(instance=row, user=self.user)
            expected_input = expected * 1000 if kind == "volume" else expected
            self.assertAlmostEqual(edited.initial["amount"], expected_input)

    def test_breastfeeding_clears_measured_quantity_and_keeps_duration(self):
        row = Feeding.objects.create(
            child=self.child,
            start=self.end - timedelta(minutes=15),
            end=self.end,
            method="left breast",
            type="breast milk",
            amount=100,
            amount_kind="volume",
        )
        row.refresh_from_db()
        self.assertIsNone(row.amount)
        self.assertEqual(row.amount_kind, "")
        self.assertEqual(row.duration, timedelta(minutes=15))

    def test_unknown_legacy_amount_remains_unknown(self):
        row = Feeding.objects.create(
            child=self.child,
            start=self.end,
            end=self.end,
            method="bottle",
            type="formula",
            amount=120,
        )
        form = FeedingForm(instance=row, user=self.user)
        self.assertEqual(form.initial["amount"], 120)
        self.assertEqual(form.initial["amount_unit"], "")
