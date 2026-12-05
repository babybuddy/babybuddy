"""Profile-based growth references keep old children unclassified."""

from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, patch
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from core.forms import ChildForm
from core.models import Child
from core.widgets import PillRadioSelect
from reports import services


class ChildReferenceTests(SimpleTestCase):
    def test_child_form_accepts_explicit_choices_and_keeps_unknown_default(self):
        form = ChildForm()
        self.assertEqual(Child().sex, "")
        self.assertIsInstance(form.fields["sex"].widget, PillRadioSelect)
        for choice in ("", "boy", "girl"):
            self.assertEqual(form.fields["sex"].clean(choice), choice)
        with self.assertRaises(ValidationError):
            form.fields["sex"].clean("invalid")

    def test_auto_off_and_legacy_references(self):
        user = Mock(is_active=True)
        for profile, requested, expected in [
            ("girl", "auto", "girl"),
            ("boy", "auto", "boy"),
            ("", "auto", ""),
            ("girl", "off", ""),
            ("girl", "boy", "boy"),
        ]:
            child = SimpleNamespace(
                sex=profile, birth_date=date(2026, 1, 1), due_date=None
            )
            with (
                patch.object(services, "access_expired", return_value=False),
                patch.object(services.models.Child.objects, "get", return_value=child),
                patch.object(
                    services.models.HeadCircumference.objects, "filter", return_value=[]
                ),
                patch.object(services, "head_reference", return_value=[]) as refs,
                patch.object(
                    services.insights, "growth", return_value={"data": [], "layout": {}}
                ),
            ):
                result = services.report_data(user, 1, "head-circumference", requested)
            self.assertEqual(result["reference_sex"], expected)
            self.assertEqual(
                result["reference_missing"], requested == "auto" and not expected
            )
            if expected:
                refs.assert_called_once_with(expected)
            else:
                refs.assert_not_called()
