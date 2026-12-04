"""Frequency metadata contracts without database access."""

from unittest.mock import patch
from django import forms
from django.test import SimpleTestCase
from core import models
from core.widgets import TagsEditor
from dashboard.workspace.form_projection import project_form, TagField
from dashboard.workspace.tag_usage import diaper_tag_counts


class DiaperTagUsageTests(SimpleTestCase):
    @patch("dashboard.workspace.tag_usage.Tagged.objects.filter")
    def test_counts_saved_diapers_only(self, query):
        query.return_value.values.return_value.annotate.return_value = [
            {"tag__name": "Wet", "usage_count": 12}
        ]
        self.assertEqual(diaper_tag_counts(), {"Wet": 12})
        query.assert_called_once_with(
            content_type__app_label="core", content_type__model="diaperchange"
        )
        expression = query.return_value.values.return_value.annotate.call_args.kwargs[
            "usage_count"
        ]
        self.assertTrue(expression.distinct)

    @patch(
        "dashboard.workspace.form_projection.diaper_tag_counts",
        return_value={"Wet": 12},
    )
    @patch.object(models.Tag.objects, "order_by")
    def test_projection_keeps_complete_catalog_and_adds_frequency(self, query, counts):
        query.return_value.values.return_value = [
            {"name": "Wet", "color": "#123456"},
            {"name": "Unused", "color": "#123456"},
        ]

        class Example(forms.ModelForm):
            tags = TagField(widget=TagsEditor, required=False)

            class Meta:
                model = models.DiaperChange
                fields = ["tags"]

        suggestions = project_form(Example())[0]["suggestions"]
        self.assertEqual([s["usage_count"] for s in suggestions], [12, 0])
        counts.assert_called_once_with()
