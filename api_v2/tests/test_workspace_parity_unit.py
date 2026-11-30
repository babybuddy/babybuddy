"""Classic interaction contracts tested without database access."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock, MagicMock, patch
from django import forms
from django.test import SimpleTestCase, RequestFactory
from django.forms.models import ModelChoiceIteratorValue
from core import models
from core.widgets import ChildRadioSelect, PillRadioSelect, TagsEditor
from dashboard.workspace import timers, accounts, form_projection as projection
from api_v2 import workspace as api

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)


class InteractionProjectionTests(SimpleTestCase):
    @patch.object(models.Tag.objects, "order_by")
    def test_includes_all_tag_suggestions_without_truncation(self, tags):
        suggestions = [
            {"name": f"Tag {index}", "color": "#123456"} for index in range(300)
        ]
        tags.return_value.values.return_value = suggestions

        class Example(forms.Form):
            tags = projection.TagField(widget=TagsEditor, required=False)

        field = projection.project_form(Example())[0]
        self.assertEqual(
            field["suggestions"],
            [dict(item, category="", category_id=None) for item in suggestions],
        )

    @patch.object(models.Tag.objects, "order_by")
    def test_preserves_radio_child_photos_advanced_fields_and_recent_tags(self, tags):
        tags.return_value.values.return_value = [{"name": "Recent", "color": "#123456"}]
        first = SimpleNamespace(picture=SimpleNamespace(url="/photo.jpg"))
        second = SimpleNamespace(picture=None)

        class Example(forms.Form):
            fieldsets = [{"fields": ["notes", "tags"], "layout": "advanced"}]
            child = forms.ChoiceField(
                widget=ChildRadioSelect,
                choices=[
                    ("", "Empty"),
                    (ModelChoiceIteratorValue(1, first), "First"),
                    (ModelChoiceIteratorValue(2, second), "Second"),
                ],
            )
            method = forms.ChoiceField(
                widget=PillRadioSelect, choices=[("left", "Left"), ("right", "Right")]
            )
            notes = forms.CharField(required=False)
            tags = projection.TagField(widget=TagsEditor, required=False)

        fields = {field["name"]: field for field in projection.project_form(Example())}
        self.assertEqual(fields["child"]["type"], "child-choice")
        self.assertEqual(
            fields["child"]["options"],
            [
                {"value": "1", "label": "First", "image": "/photo.jpg"},
                {"value": "2", "label": "Second", "image": None},
            ],
        )
        self.assertEqual(fields["method"]["type"], "radio")
        self.assertTrue(fields["notes"]["advanced"])
        self.assertFalse(fields["method"]["advanced"])
        self.assertEqual(fields["tags"]["suggestions"][0]["name"], "Recent")
        tags.assert_called_once_with("-last_used", "name")

    def test_preserves_fieldset_order_checkbox_groups_and_numeric_bounds(self):
        class Example(forms.Form):
            fieldsets = [
                {"fields": ["amount"]},
                {
                    "fields": ["wet", "solid"],
                    "layout": "choices",
                    "layout_attrs": {"label": "Contents"},
                },
            ]
            wet = forms.BooleanField(required=False)
            solid = forms.BooleanField(required=False)
            amount = forms.IntegerField(
                min_value=0, max_value=10, widget=forms.NumberInput(attrs={"step": 2})
            )
            notes = forms.CharField(required=False)

        fields = projection.project_form(Example())
        self.assertEqual(
            [field["name"] for field in fields], ["amount", "wet", "solid", "notes"]
        )
        self.assertEqual(fields[0]["min"], "0")
        self.assertEqual(fields[0]["max"], "10")
        self.assertEqual(fields[0]["step"], "2")
        self.assertEqual(fields[1]["group"], "Contents")
        self.assertEqual(fields[2]["group"], "Contents")
        self.assertIsNone(fields[3]["group"])

    def test_preferences_keep_disabled_and_duration_values(self):
        settings = SimpleNamespace(
            dashboard_refresh_rate=timedelta(minutes=1),
            dashboard_hide_age=timedelta(days=2),
            dashboard_hide_empty=True,
        )
        self.assertEqual(
            accounts.preferences(SimpleNamespace(settings=settings)),
            {"refresh_seconds": 60, "hide_age_seconds": 172800, "hide_empty": True},
        )
        settings.dashboard_refresh_rate = None
        settings.dashboard_hide_age = None
        self.assertEqual(
            accounts.preferences(SimpleNamespace(settings=settings))["refresh_seconds"],
            0,
        )


class TimerTests(SimpleTestCase):
    @patch.object(timers, "allowed", return_value=True)
    @patch.object(timers, "resolve")
    @patch.object(timers.timezone, "now", return_value=NOW)
    def test_status_uses_server_clock_owner_and_permissions(
        self, now, resolve, allowed
    ):
        timer = MagicMock(
            pk=1,
            start=NOW - timedelta(seconds=61),
            child="Baby",
            active=True,
            user_username="Owner",
        )
        timer.__str__.return_value = "Timer"
        timer.can_be_consumed_by.return_value = True
        resolve.return_value.model.objects.select_related.return_value.get.return_value = (
            timer
        )
        result = timers.status("user", 1)
        self.assertEqual(result["duration_seconds"], 61)
        self.assertEqual(result["owner"], "Owner")
        self.assertTrue(result["can_convert"])
        timer.child = None
        timer.start = NOW + timedelta(seconds=5)
        timer.can_be_consumed_by.return_value = False
        result = timers.status("user", 1)
        self.assertEqual(result["duration_seconds"], 0)
        self.assertEqual(result["child"], "")
        self.assertFalse(result["can_convert"])

    @patch.object(timers, "resolve")
    @patch.object(timers, "save_entry", return_value={"id": 1, "kind": "timers"})
    @patch.object(timers.models.Child, "objects")
    @patch.object(timers.timezone, "now", return_value=NOW)
    def test_quick_start_selects_explicit_or_only_child_before_saving(
        self, now, children, save, resolve
    ):
        children.get.return_value = SimpleNamespace(pk=7)
        self.assertEqual(timers.quick_start.__wrapped__("user", 7)["id"], 1)
        save.assert_called_with(
            "user", "timers", {"child": 7, "name": "", "start": NOW.isoformat()}
        )
        children.count.return_value = 1
        children.first.return_value = SimpleNamespace(pk=9)
        timers.quick_start.__wrapped__("user")
        self.assertEqual(save.call_args.args[2]["child"], 9)
        children.count.return_value = 2
        timers.quick_start.__wrapped__("user")
        self.assertEqual(save.call_args.args[2]["child"], "")
        children.get.side_effect = models.Child.DoesNotExist
        save.reset_mock()
        with self.assertRaises(models.Child.DoesNotExist):
            timers.quick_start.__wrapped__("user", 99)
        save.assert_not_called()

    @patch.object(api, "timers")
    def test_timer_transport_delegates(self, service):
        request = RequestFactory().get("/")
        request.user = "user"
        api.timer_status(request, 3)
        service.status.assert_called_once_with("user", 3)
        api.timer_start(request, api.TimerStartInput(child_id=2))
        service.quick_start.assert_called_once_with("user", 2)
