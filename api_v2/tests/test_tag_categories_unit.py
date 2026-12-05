"""Unit tests for category scope and form projection without persistence."""

from unittest.mock import patch
from django import forms
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from core import models
from core.tag_categories import TagCategory, applies_to, validate_form_types
from core.tag_category_forms import FormScopeField, TagCategoryForm
from core.widgets import TagsEditor
from dashboard.workspace.form_projection import project_form, TagField


class TagCategoryUnitTests(SimpleTestCase):
    def test_scope_validation_and_matching(self):
        for valid in ([], ["feeding", "diaperchange"]):
            validate_form_types(valid)
        for invalid in (None, {}, "feeding", ["invalid"], [{}]):
            with self.subTest(value=invalid), self.assertRaises(ValidationError):
                validate_form_types(invalid)
        self.assertTrue(applies_to([], "feeding"))
        self.assertTrue(applies_to(["feeding"], "feeding"))
        self.assertTrue(applies_to(["feeding"], None))
        self.assertFalse(applies_to(["feeding"], "diaperchange"))
        self.assertEqual(str(TagCategory(name="Health")), "Health")

    def test_scope_field_accepts_transport_and_native_values(self):
        field = TagCategoryForm.base_fields["form_types"]
        self.assertEqual(
            field.clean("feeding, diaperchange"), ["feeding", "diaperchange"]
        )
        self.assertEqual(field.clean(["feeding"]), ["feeding"])
        self.assertEqual(field.clean("*"), [])
        self.assertEqual(field.clean(None), [])
        with self.assertRaises(ValidationError):
            field.clean("unknown")
        projected = project_form(
            TagCategoryForm(instance=TagCategory(name="Health", form_types=["note"]))
        )
        self.assertEqual(projected[1]["type"], "multi-choice")
        self.assertEqual(projected[1]["value"], "note")
        self.assertEqual(projected[1]["options"][0]["value"], "*")

    @patch.object(models.Tag.objects, "order_by")
    def test_suggestions_follow_form_scope_and_keep_legacy_tags(self, query):
        query.return_value.values.return_value = [
            {"name": "General", "color": "#123456"},
            {
                "name": "Bottle",
                "color": "#123456",
                "category_id": 1,
                "category__name": "Feeding",
                "category__form_types": ["feeding"],
            },
            {
                "name": "Wet",
                "color": "#123456",
                "category_id": 2,
                "category__name": "Diapers",
                "category__form_types": ["diaperchange"],
            },
        ]

        class Example(forms.ModelForm):
            tags = TagField(widget=TagsEditor, required=False)

            class Meta:
                model = models.Feeding
                fields = ["tags"]

        field = project_form(Example(initial={"tags": [models.Tag(name="Wet")]}))[0]
        self.assertEqual(
            [item["name"] for item in field["suggestions"]], ["General", "Bottle"]
        )
        self.assertEqual(field["suggestions"][1]["category"], "Feeding")
        self.assertEqual(field["value"], "Wet")
