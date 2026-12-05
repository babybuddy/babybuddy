"""Incident behavior with persistence and clocks isolated."""

from datetime import datetime, timezone
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.utils.translation import override

from core.incident_forms import IncidentForm, IncidentTypeForm
from core.incident_models import Incident, IncidentType
from core.widgets import ChildRadioSelect, PillRadioSelect
from dashboard.read_model import record_data
from dashboard.workspace import catalog, resources


class IncidentUnitTests(SimpleTestCase):
    def test_editing_seed_preserves_its_source_unless_renamed(self):
        situation = IncidentType(id=1, name="Fever", seed_name="Fever")
        with override("pt-br"):
            form = IncidentTypeForm(instance=situation)
            self.assertEqual(form.initial["name"], "Febre")
            form.cleaned_data = {"name": "Febre"}
            self.assertEqual(form.clean_name(), "Fever")
            form.cleaned_data = {"name": "Another situation"}
            self.assertEqual(form.clean_name(), "Another situation")
        form = IncidentTypeForm()
        form.cleaned_data = {"name": "New situation"}
        self.assertEqual(form.clean_name(), "New situation")

    def test_seed_names_translate_but_user_names_remain_literal(self):
        with override("pt-br"):
            self.assertEqual(
                str(IncidentType(name="Fever", seed_name="Fever")), "Febre"
            )
            self.assertEqual(str(IncidentType(name="Fever")), "Fever")
            self.assertEqual(
                str(IncidentType(name="Custom", seed_name="Fever")), "Custom"
            )
        with override("en"):
            self.assertEqual(
                str(IncidentType(name="Fever", seed_name="Fever")), "Fever"
            )

    def test_seed_is_idempotent_and_uses_migration_database(self):
        migration = import_module("core.migrations.0049_incident_tracking")
        apps, editor = Mock(), Mock()
        editor.connection.alias = "upgrade"
        migration.seed_situations(apps, editor)
        apps.get_model.assert_called_once_with("core", "IncidentType")
        manager = apps.get_model.return_value.objects.using
        self.assertEqual(manager.call_count, 5)
        manager.assert_called_with("upgrade")
        calls = manager.return_value.get_or_create.call_args_list
        self.assertEqual(
            [call.kwargs["name"] for call in calls],
            ["Projectile vomiting", "Bleeding", "Fever", "Reflux", "Severe cough"],
        )
        self.assertTrue(
            all(
                call.kwargs["defaults"]["seed_name"] == call.kwargs["name"]
                for call in calls
            )
        )

    def test_fields_required_optional_and_direct_choices(self):
        form = IncidentForm()
        self.assertEqual(
            list(form.fields), ["child", "situation", "time", "intensity", "notes"]
        )
        for value in ("", "mild", "moderate", "severe"):
            self.assertEqual(form.fields["intensity"].clean(value), value)
        with self.assertRaises(ValidationError):
            form.fields["intensity"].clean("invalid")
        self.assertIsInstance(form.fields["child"].widget, ChildRadioSelect)
        self.assertIsInstance(form.fields["situation"].widget, PillRadioSelect)
        for name in ("child", "situation", "time"):
            with self.assertRaises(ValidationError):
                form.fields[name].clean("")
        self.assertEqual(form.fields["notes"].clean(""), "")
        with self.assertRaises(ValidationError):
            form.fields["time"].clean("not-a-date")
        name = IncidentTypeForm().fields["name"]
        self.assertEqual(name.clean("  Rash  "), "Rash")
        for value in (" ", "x" * 121):
            with self.assertRaises(ValidationError):
                name.clean(value)

    def test_history_uses_situation_and_notes(self):
        situation = IncidentType(id=1, name="Fever", seed_name="Fever")
        incident = Incident(
            id=2,
            child_id=3,
            situation=situation,
            time=datetime(2026, 1, 1, tzinfo=timezone.utc),
            notes="Observed",
        )
        with (
            patch("taggit.managers._TaggableManager.names", return_value=[]),
            override("pt-br"),
        ):
            self.assertEqual(str(incident), "Febre")
            record = record_data(incident, "incidents", "time", "incident")
        self.assertIn({"label": "Situação", "value": "Febre"}, record["details"])
        self.assertEqual(record["child_id"], 3)
        self.assertEqual(record["notes"], "Observed")
        self.assertEqual(record["id"], "incidents:2")

    def test_permissions_require_child_catalog_and_action(self):
        resource = next(r for r in catalog.RESOURCES if r.kind == "incidents")
        for permissions, expected in [
            ({"core.add_incident"}, False),
            ({"core.add_incident", "core.view_child"}, False),
            ({"core.view_child", "core.view_incidenttype"}, False),
            ({"core.add_incident", "core.view_child", "core.view_incidenttype"}, True),
        ]:
            user = Mock()
            user.has_perm.side_effect = permissions.__contains__
            self.assertEqual(catalog.allowed(user, resource, "add"), expected)

    def test_referenced_situation_cannot_be_deleted(self):
        instance = Mock()
        resource = Mock()
        resource.model.objects.select_for_update.return_value.get.return_value = (
            instance
        )
        for referenced in (True, False):
            with (
                patch.object(resources, "resolve", return_value=resource),
                patch.object(resources.models.Incident.objects, "filter") as query,
            ):
                query.return_value.exists.return_value = referenced
                if referenced:
                    with self.assertRaises(ValidationError):
                        resources.delete_entry.__wrapped__(
                            Mock(), "incident-types", 1, ""
                        )
                    instance.delete.assert_not_called()
                else:
                    self.assertEqual(
                        resources.delete_entry.__wrapped__(
                            Mock(), "incident-types", 1, ""
                        ),
                        {"ok": True},
                    )
                    instance.delete.assert_called_once()
