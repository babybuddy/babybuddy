"""Profile-selected units are transmitted without exposing a form selector."""

from types import SimpleNamespace
from django import forms
from django.test import SimpleTestCase
from core.measurement_forms import MeasurementFields, MeasurementInput
from dashboard.workspace.form_projection import project_form
from api_v2.workspace import FieldOutput


class FormBoundary(forms.Form):
    weight = forms.FloatField()

    def __init__(self, *args, user=None, instance=None, **kwargs):
        self.user = user
        self.instance = instance or SimpleNamespace(pk=None)
        super().__init__(*args, **kwargs)


class ProfileWeightForm(MeasurementFields, FormBoundary):
    quantity = "weight"
    measurement_field = "weight"


class ProfileUnitLabelsTests(SimpleTestCase):
    def test_profile_unit_is_hidden_but_transmitted_with_visible_suffix(self):
        user = SimpleNamespace(settings=SimpleNamespace(weight_unit="g"))
        form = ProfileWeightForm(user=user)
        self.assertTrue(form.fields["unit"].widget.is_hidden)
        fields = {field["name"]: field for field in project_form(form)}
        self.assertEqual(fields["weight"]["unit"], "g")
        self.assertEqual(fields["unit"]["type"], "hidden")
        self.assertEqual(fields["unit"]["value"], "g")
        self.assertEqual(FieldOutput(**fields["weight"]).unit, "g")
        self.assertEqual(FieldOutput(**fields["unit"]).type, "hidden")
        self.assertNotIn("<select", str(form["unit"]))
        self.assertIn('type="hidden"', str(form["unit"]))
        self.assertIn("unit-weight", str(form["weight"]))
        self.assertIn(">g</span>", str(form["weight"]))

    def test_submitted_unit_matches_display_even_after_profile_change(self):
        user = SimpleNamespace(settings=SimpleNamespace(weight_unit="kg"))
        form = ProfileWeightForm(user=user, data={"weight": "4000", "unit": "g"})
        self.assertEqual(form.fields["weight"].widget.attrs["data-unit-label"], "g")
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["weight"], 4)
        self.assertEqual(form.cleaned_data["unit"], "kg")

    def test_classic_widget_preserves_existing_accessibility_description(self):
        widget = MeasurementInput(
            attrs={"data-unit-label": "°F", "aria-describedby": "help-temperature"}
        )
        context = widget.get_context("temperature", 98.6, {"id": "id_temperature"})[
            "widget"
        ]
        self.assertEqual(context["unit_label"], "°F")
        self.assertEqual(
            context["attrs"]["aria-describedby"], "help-temperature unit-temperature"
        )
        self.assertEqual(context["attrs"]["id"], "id_temperature")

    def test_classic_hidden_unit_has_no_orphan_label(self):
        from django.template.loader import render_to_string

        form = ProfileWeightForm()
        hidden = render_to_string("babybuddy/form_field.html", {"field": form["unit"]})
        self.assertIn('type="hidden"', hidden)
        self.assertNotIn("<label", hidden)
        visible = render_to_string(
            "babybuddy/form_field.html", {"field": form["weight"]}
        )
        self.assertIn("<label", visible)
        self.assertIn('class="input-group-text"', visible)
        self.assertIn("kg</span>", visible)
