"""Bath and cream units isolate persistence and clocks."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch
from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase
from ninja.errors import HttpError
from core.bath_models import Bath
from core.bath_forms import BathForm
from core.diaper_care_forms import DiaperCareFields
from core.models import DiaperChange, Child
from dashboard import bath_summary as service
from dashboard.workspace.catalog import resolve, allowed, RESOURCES
from api_v2 import baths as api

NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


class CreamForm(DiaperCareFields, forms.ModelForm):
    class Meta:
        model = DiaperChange
        fields = ["rash_cream"]


class BathCareUnits(SimpleTestCase):
    def test_bath_model_form_and_time(self):
        self.assertEqual(list(BathForm().fields), ["child", "time", "notes"])
        bath = Bath(child_id=1, time=NOW, notes="")
        self.assertEqual(str(bath), "Bath")
        with patch("core.bath_models.timezone.now", return_value=NOW):
            bath.clean()
            bath.time = NOW + timedelta(seconds=1)
            with self.assertRaises(ValidationError):
                bath.clean()
            bath.time = None
            bath.clean()

    def test_reusable_default_choice_and_omitted_edit(self):
        for data, expected in [
            ({}, False),
            ({"reusable": True}, True),
            ({"reusable": "false"}, False),
        ]:
            form = CreamForm(data)
            self.assertTrue(form.is_valid(), form.errors)
            self.assertIs(form.cleaned_data["reusable"], expected)
        form = CreamForm({}, instance=DiaperChange(pk=1, reusable=True))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertTrue(form.cleaned_data["reusable"])
        from importlib import import_module

        migration = import_module("core.migrations.0064_diaperchange_reusable")
        self.assertIs(migration.Migration.operations[0].field.default, False)

    def test_cream_choices_unknown_and_historical_values(self):
        self.assertEqual(CreamForm().initial["rash_cream"], "false")
        self.assertEqual(
            CreamForm(initial={"rash_cream": "true"}).initial["rash_cream"], "true"
        )
        for value, expected in [
            (True, True),
            (False, False),
            ("true", True),
            ("false", False),
            ("", None),
        ]:
            form = CreamForm({"rash_cream": value})
            self.assertTrue(form.is_valid(), form.errors)
            self.assertIs(form.cleaned_data["rash_cream"], expected)
        self.assertFalse(CreamForm({"rash_cream": "maybe"}).is_valid())
        for value in [True, False, None]:
            instance = DiaperChange(pk=3, rash_cream=value)
            form = CreamForm({}, instance=instance)
            self.assertTrue(form.is_valid())
            self.assertIs(form.cleaned_data["rash_cream"], value)
            self.assertEqual(
                CreamForm(instance=instance)["rash_cream"].value(),
                "true" if value is True else "false" if value is False else None,
            )
        self.assertTrue(CreamForm({}).is_valid())

    def test_summary_empty_latest_and_child_boundary(self):
        with (
            patch.object(service, "resolve") as auth,
            patch.object(Child.objects, "get") as child,
            patch.object(Bath.objects, "filter") as query,
            patch.object(service.timezone, "now", return_value=NOW),
        ):
            user = Mock()
            query.return_value.order_by.return_value.first.return_value = None
            self.assertIsNone(service.bath_summary(user, 7)["latest_at"])
            query.return_value.order_by.return_value.first.return_value = Bath(
                time=NOW - timedelta(days=2)
            )
            self.assertEqual(service.bath_summary(user, 7)["elapsed_seconds"], 172800)
            query.assert_called_with(child_id=7)
            auth.assert_called_with(user, "baths", "view")
            child.assert_called_with(pk=7)
            child.side_effect = Child.DoesNotExist
            with self.assertRaises(Child.DoesNotExist):
                service.bath_summary(user, 8)

    def test_permissions_and_endpoint_errors(self):
        user = Mock(is_active=True)
        resource = next(r for r in RESOURCES if r.kind == "baths")
        with patch("dashboard.workspace.catalog.access_expired", return_value=False):
            user.has_perm.side_effect = lambda p: p == "core.view_bath"
            self.assertFalse(allowed(user, resource, "view"))
            with self.assertRaises(PermissionDenied):
                resolve(user, "baths", "view")
            user.has_perm.return_value = True
            user.has_perm.side_effect = None
            self.assertIs(resolve(user, "baths", "view"), resource)
        request = SimpleNamespace(user=user)
        with patch.object(
            api, "bath_summary", return_value={"latest_at": None}
        ) as use_case:
            self.assertEqual(api.summary(request, 7), {"latest_at": None})
            for error, status in [(PermissionDenied, 403), (Child.DoesNotExist, 404)]:
                use_case.side_effect = error
                with self.assertRaises(HttpError) as caught:
                    api.summary(request, 7)
                self.assertEqual(caught.exception.status_code, status)

    def test_migration_and_legacy_serializer_are_additive(self):
        from importlib import import_module
        from api.serializers import DiaperChangeSerializer

        migration = import_module("core.migrations.0050_diaperchange_rash_cream_bath")
        self.assertEqual(
            migration.Migration.dependencies, [("core", "0049_incident_tracking")]
        )
        field = migration.Migration.operations[0].field
        self.assertTrue(field.null)
        self.assertTrue(field.blank)
        serializer = DiaperChangeSerializer()
        self.assertFalse(serializer.fields["rash_cream"].required)
        self.assertTrue(serializer.fields["rash_cream"].allow_null)

    def test_diaper_field_initial_none_and_read_projection(self):
        from dashboard.read_model import record_data
        from dashboard.workspace.form_projection import project_form

        self.assertEqual(
            CreamForm(initial={"rash_cream": None}).initial["rash_cream"], "false"
        )
        self.assertEqual(project_form(CreamForm())[0]["value"], "false")
        for value, expected in [(True, "Yes"), (False, "No"), (None, None)]:
            tags = Mock()
            tags.names.return_value = []
            row = SimpleNamespace(
                pk=1,
                child_id=7,
                time=NOW,
                rash_cream=value,
                tags=tags,
                _meta=DiaperChange._meta,
            )
            result = record_data(row, "changes", "time", "diaperchange")
            self.assertEqual(
                [item["value"] for item in result["details"]],
                [] if expected is None else [expected],
            )
