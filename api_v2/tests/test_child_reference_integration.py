"""Persist the child's selection without changing their existing records."""

from datetime import date
from django.test import TestCase
from core.models import Child
from core.forms import ChildForm


class ChildReferenceIntegrationTests(TestCase):
    def test_profile_choice_persists_and_omitted_choice_is_unknown(self):
        child = Child.objects.create(first_name="Test", birth_date=date(2026, 1, 1))
        self.assertEqual(child.sex, "")
        form = ChildForm(
            data={
                "first_name": "Test",
                "birth_date": "2026-01-01",
                "sex": "girl",
                "diaper_interval_mode": "off",
            },
            instance=child,
        )
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        child.refresh_from_db()
        self.assertEqual(child.sex, "girl")
        self.assertEqual(child.birth_date, date(2026, 1, 1))
