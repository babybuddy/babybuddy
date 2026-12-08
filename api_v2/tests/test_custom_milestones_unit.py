"""Custom milestone units with mocked persistence, UUIDs and constraint queries."""

import importlib
from decimal import Decimal
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import UUID
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase, RequestFactory
from core.milestone_models import DevelopmentalMilestone
from core.milestones import custom, services
from api_v2 import milestones as api

VALUES = dict(
    name="First puzzle",
    description="Places a piece.",
    minimum_months="12",
    maximum_months="18",
    source_name="",
    source_url="",
)


class CustomMilestoneUnits(SimpleTestCase):
    def test_model_validation_and_form_limits(self):
        with patch.object(DevelopmentalMilestone, "validate_constraints"):
            form = custom.MilestoneForm(VALUES)
            self.assertTrue(form.is_valid(), form.errors)
            for changes, field in [
                ({"name": " "}, "name"),
                ({"minimum_months": "-1"}, "minimum_months"),
                ({"maximum_months": "217"}, "maximum_months"),
                ({"maximum_months": "11"}, "maximum_months"),
                ({"source_url": "javascript:alert(1)"}, "source_url"),
                ({"minimum_months": "NaN"}, "minimum_months"),
                ({"maximum_months": "12.34"}, "maximum_months"),
            ]:
                form = custom.MilestoneForm({**VALUES, **changes})
                self.assertFalse(form.is_valid())
                self.assertIn(field, form.errors)
            self.assertTrue(
                custom.MilestoneForm(
                    {**VALUES, "minimum_months": "0", "maximum_months": "0"}
                ).is_valid()
            )
            self.assertTrue(
                custom.MilestoneForm(
                    {**VALUES, "source_url": "https://example.com/"}
                ).is_valid()
            )
        DevelopmentalMilestone(minimum_months=None, maximum_months=None).clean()
        row = DevelopmentalMilestone(
            minimum_months=Decimal(4), maximum_months=Decimal(3)
        )
        with self.assertRaises(ValidationError):
            row.clean()
        module = importlib.import_module("core.migrations.0052_developmentalmilestone")
        self.assertEqual(module.Migration.operations[0].name, "DevelopmentalMilestone")

    def test_creation_permissions_form_projection_and_save(self):
        user = Mock()
        user.has_perm.return_value = True
        with patch.object(custom, "require_active") as active:
            fields = custom.form_fields(user)["fields"]
            self.assertEqual([f["name"] for f in fields], list(VALUES))
            self.assertEqual(fields[2]["type"], "number")
            user.has_perm.return_value = False
            with self.assertRaises(PermissionDenied):
                custom.form_fields(user)
            with self.assertRaises(PermissionDenied):
                custom.create(user, VALUES)
            user.has_perm.return_value = True
            active.side_effect = PermissionDenied
            with self.assertRaises(PermissionDenied):
                custom.form_fields(user)
        with (
            patch.object(custom, "require_create"),
            patch.object(custom.transaction, "atomic"),
            patch.object(DevelopmentalMilestone, "validate_constraints"),
            patch.object(
                custom.MilestoneForm,
                "save",
                return_value=SimpleNamespace(pk=UUID(int=1)),
            ) as save,
        ):
            self.assertEqual(
                custom.create(user, VALUES)["code"],
                "custom_00000000-0000-0000-0000-000000000001",
            )
            save.assert_called_once()
            with self.assertRaises(ValidationError):
                custom.create(user, {**VALUES, "name": ""})

    def test_custom_projection_and_hidden_catalog_permissions(self):
        user = Mock()
        user.has_perm.return_value = True
        row = SimpleNamespace(
            pk=UUID(int=1),
            name="First puzzle",
            description="Places a piece.",
            minimum_months=Decimal(12),
            maximum_months=Decimal(18),
            source_name="",
            source_url="",
        )
        with patch.object(DevelopmentalMilestone.objects, "all") as query:
            query.return_value.order_by.return_value = [row]
            catalog, sources, descriptions = custom.catalog_for(user)
            self.assertEqual(len(catalog), 59)
            code = catalog[-1].code
            self.assertEqual(sources[code]["name"], "Personal milestone")
            self.assertEqual(descriptions[code], row.description)
            row.source_name = "Family notes"
            self.assertEqual(custom.catalog_for(user)[1][code]["name"], "Family notes")
            user.has_perm.return_value = False
            query.reset_mock()
            self.assertEqual(len(custom.catalog_for(user)[0]), 58)
            query.assert_not_called()

    def test_endpoints_delegate_and_reject_extra_fields(self):
        request = RequestFactory().post("/")
        request.user = Mock()
        request._dont_enforce_csrf_checks = True
        with patch.object(custom, "form_fields", return_value={"fields": []}) as form:
            self.assertEqual(api.definition_form(request), {"fields": []})
            form.assert_called_once_with(request.user)
        with patch.object(
            custom, "create", return_value={"code": "custom_1"}
        ) as create:
            self.assertEqual(
                api.create_definition(request, api.DefinitionInput(**VALUES)),
                {"code": "custom_1"},
            )
            create.assert_called_once_with(
                request.user, VALUES, seen_before=False, child_id=None, achieved_on=None
            )
        with self.assertRaises(ValueError):
            api.DefinitionInput(**VALUES, unknown=True)

    def test_seen_before_validates_child_permissions_and_date_before_atomic_save(self):
        user = Mock()
        child = SimpleNamespace(birth_date=date(2026, 1, 1))
        with (
            patch.object(custom, "require_create"),
            patch.object(DevelopmentalMilestone, "validate_constraints"),
            patch.object(custom.transaction, "atomic") as atomic,
            patch.object(
                custom.MilestoneForm,
                "save",
                return_value=SimpleNamespace(pk=UUID(int=1)),
            ) as save,
            patch.object(services, "require_child", return_value=child),
            patch.object(
                services, "permissions", return_value={"can_mark": True}
            ) as permissions,
            patch.object(services.timezone, "localdate", return_value=date(2026, 6, 1)),
            patch.object(custom.MilestoneAchievement.objects, "create") as record,
        ):
            with self.assertRaises(ValidationError):
                custom.create(user, VALUES, True)
            with self.assertRaises(ValidationError):
                custom.create(user, VALUES, True, 2, None)
            with self.assertRaises(ValidationError):
                custom.create(user, VALUES, True, 2, date(2026, 7, 1))
            save.assert_not_called()
            custom.create(user, VALUES, True, 2, date(2026, 3, 1))
            record.assert_called_once_with(
                child=child,
                code="custom_00000000-0000-0000-0000-000000000001",
                achieved_on=date(2026, 3, 1),
            )
            atomic.assert_called_once()
            permissions.return_value = {"can_mark": False}
            with self.assertRaises(PermissionDenied):
                custom.create(user, VALUES, True, 2, date(2026, 3, 1))
