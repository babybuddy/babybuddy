"""Verify the live projection uses persisted sources without writing BMI rows."""

from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase
from core.models import BMI, Child, Height, Weight
from reports.bmi_estimates import estimates


class BmiWindowIntegrationTests(TestCase):
    def test_symmetric_window_period_and_live_recalculation(self):
        user = get_user_model().objects.create_superuser("bmi-window", password="test")
        child = Child.objects.create(first_name="Window", birth_date=date(2026, 1, 1))
        other = Child.objects.create(first_name="Other", birth_date=date(2026, 1, 1))
        Weight.objects.create(child=child, date=date(2026, 11, 15), weight=4, unit="kg")
        height = Height.objects.create(
            child=child, date=date(2026, 11, 20), height=50, unit="cm"
        )
        Height.objects.create(
            child=other, date=date(2026, 11, 15), height=100, unit="cm"
        )
        self.assertEqual(
            estimates(user, child.pk, date(2026, 11, 20), date(2026, 11, 20)),
            [{"at": "2026-11-20", "value": 16}],
        )
        self.assertEqual(
            estimates(user, child.pk, date(2026, 11, 15), date(2026, 11, 15)),
            [{"at": "2026-11-15", "value": 16}],
        )
        height.height = 100
        height.save()
        self.assertEqual([row["value"] for row in estimates(user, child.pk)], [4, 4])
        height.date = date(2026, 11, 21)
        height.save()
        self.assertEqual(estimates(user, child.pk), [])
        self.assertEqual(BMI.objects.count(), 0)
