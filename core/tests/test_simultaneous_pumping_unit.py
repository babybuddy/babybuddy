from types import SimpleNamespace
from unittest.mock import Mock, patch
from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase
from core.simultaneous_pumping import expression_side, validate_expression
from core.simultaneous_pumping_forms import SimultaneousPumpingFields
from core.simultaneous_pumping_service import (
    persist_expression,
    require_permission,
    validate_linked_pumping,
)
from dashboard.simultaneous_pumping import expression_details


class FormBoundary(forms.Form):
    type = forms.CharField()
    method = forms.CharField()
    child = forms.Field()

    def __init__(self, *args, instance, user, **kwargs):
        self.instance, self.user = instance, user
        super().__init__(*args, **kwargs)

    def _save_m2m(self):
        pass


class ExpressionForm(SimultaneousPumpingFields, FormBoundary):
    pass


class ExpressionUnitTests(SimpleTestCase):
    def test_legacy_clients_cannot_discard_expression_details(self):
        from api.simultaneous_pumping import protect_linked_update
        from api.serializers import (
            PumpingSerializer,
            FeedingSerializer,
            CoreModelWithDurationSerializer,
        )
        from rest_framework.exceptions import ValidationError as ApiValidationError
        from core.models import Feeding, Pumping

        self.assertFalse(protect_linked_update(None, {}))
        self.assertFalse(protect_linked_update(Pumping(), {}))
        self.assertFalse(protect_linked_update(Pumping(pk=1), {}))
        feeding = Feeding(pk=7, type="breast milk", method="left breast")
        row = Pumping(pk=1, feeding=feeding, amount=30, left_amount=0, right_amount=30)
        self.assertTrue(protect_linked_update(row, {"amount": 30}))
        with self.assertRaises(ApiValidationError):
            protect_linked_update(row, {"amount": 40})
        with patch.object(
            CoreModelWithDurationSerializer, "validate", side_effect=lambda attrs: attrs
        ):
            data = PumpingSerializer(instance=row).validate(
                {"amount": 30, "notes": "new"}
            )
            self.assertNotIn("left_amount", data)
            with self.assertRaises(ApiValidationError):
                FeedingSerializer(instance=feeding).validate({"method": "bottle"})
            self.assertEqual(
                FeedingSerializer(instance=feeding).validate({"notes": "new"}),
                {"notes": "new"},
            )

    def setUp(self):
        self.user = Mock()
        self.user.has_perms.return_value = True
        self.user.has_perm.return_value = True
        self.feeding = SimpleNamespace(
            pk=7, child_id=2, type="breast milk", method="left breast", end="instant"
        )
        self.row = SimpleNamespace(
            feeding_id=7,
            feeding=self.feeding,
            child_id=2,
            amount=30,
            left_amount=0,
            right_amount=30,
            expression_method="passive",
            amount_unit="ml",
            full_clean=Mock(),
            save=Mock(),
            delete=Mock(),
            model_name="pumping",
        )
        self.values = dict(
            type="breast milk",
            method="left breast",
            child=SimpleNamespace(pk=2),
            simultaneous_pumping=True,
            pumping_side="right",
            pumping_method="passive",
            pumping_amount_ml="30",
        )

    def test_domain_sides_methods_and_invalid_values(self):
        for side, feeding in (
            ("left", "right breast"),
            ("right", "left breast"),
            ("left", "both breasts"),
            ("right", "both breasts"),
        ):
            for method in ("active", "passive"):
                validate_expression("breast milk", feeding, side, method, 30.5)
        for index, value in (
            (0, "formula"),
            (1, "bottle"),
            (2, ""),
            (2, "left"),
            (3, ""),
            (4, None),
            (4, 0),
            (4, -1),
            (4, float("nan")),
            (4, float("inf")),
        ):
            args = ["breast milk", "left breast", "right", "passive", 30]
            args[index] = value
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                validate_expression(*args)
        self.assertEqual(expression_side(30, 0), "left")
        self.assertEqual(expression_side(0, 30), "right")
        for amounts in ((None, None), (0, 0), (1, 1)):
            self.assertEqual(expression_side(*amounts), "")

    def test_permission_and_linked_model_validation(self):
        for existing, enabled, operation in (
            (False, True, "add"),
            (True, True, "change"),
            (True, False, "delete"),
        ):
            require_permission(self.user, existing, enabled)
            self.user.has_perms.assert_called_with(
                ("core.view_pumping", f"core.{operation}_pumping")
            )
        with self.assertRaises(PermissionDenied):
            require_permission(None, False, True)
        self.user.has_perms.return_value = False
        with self.assertRaises(PermissionDenied):
            require_permission(self.user, False, True)
        validate_linked_pumping(self.row)
        for name, value in (
            ("child_id", 9),
            ("amount_unit", ""),
            ("expression_method", ""),
        ):
            before = getattr(self.row, name)
            setattr(self.row, name, value)
            with self.assertRaises(ValidationError):
                validate_linked_pumping(self.row)
            setattr(self.row, name, before)
        self.row.feeding_id = None
        validate_linked_pumping(self.row)

    @patch("core.models.Pumping")
    def test_persist_creates_updates_deletes_without_duplicate(self, model):
        query = model.objects.select_for_update.return_value.filter.return_value
        query.first.return_value = None
        persist_expression(self.feeding, None, False, None, None, None)
        model.assert_not_called()
        model.return_value = self.row
        persist_expression(self.feeding, self.user, True, "right", "passive", 30)
        model.assert_called_once_with(
            feeding=self.feeding, start="instant", end="instant"
        )
        self.row.full_clean.assert_called_once()
        self.row.save.assert_called_once()
        query.first.return_value = self.row
        persist_expression(self.feeding, self.user, True, "left", "active", 45)
        self.assertEqual((self.row.left_amount, self.row.right_amount), (45, 0))
        self.assertEqual(model.call_count, 1)
        persist_expression(self.feeding, self.user, False, None, None, None)
        self.row.delete.assert_called_once()
        self.row.full_clean.side_effect = ValidationError("rejected")
        with self.assertRaises(ValidationError):
            persist_expression(self.feeding, self.user, True, "right", "active", 20)
        self.assertEqual(self.row.save.call_count, 2)

    def make_form(self, data=None, row=None, existing=False):
        with patch("core.models.Pumping.objects") as objects:
            objects.filter.return_value.first.return_value = row
            return ExpressionForm(
                data,
                user=self.user,
                instance=SimpleNamespace(pk=7 if existing else None),
            )

    @patch("core.simultaneous_pumping_forms.persist_expression")
    def test_form_initial_validation_and_save_hook(self, persist):
        form = self.make_form(self.values)
        self.assertTrue(form.is_valid(), form.errors)
        form._save_m2m()
        persist.assert_called_once_with(
            form.instance, self.user, True, "right", "passive", 30
        )
        form = self.make_form(row=self.row, existing=True)
        self.assertEqual(form.initial["pumping_amount_ml"], 30)
        self.assertEqual(form.initial["pumping_side"], "right")
        self.assertFalse(form.fields["simultaneous_pumping"].disabled)
        bad = self.make_form({**self.values, "pumping_side": "left"})
        self.assertFalse(bad.is_valid())
        invalid = self.make_form({**self.values, "pumping_amount_ml": "nan"})
        self.assertFalse(invalid.is_valid())
        off = self.make_form(
            {
                **self.values,
                "simultaneous_pumping": False,
                "pumping_amount_ml": "invalid",
            }
        )
        self.assertTrue(off.is_valid(), off.errors)

    @patch("core.simultaneous_pumping_forms.persist_expression")
    def test_legacy_omission_preserves_existing_and_rejects_incompatible_edit(
        self, persist
    ):
        data = {k: self.values[k] for k in ("type", "method", "child")}
        for row in (None, self.row):
            form = self.make_form(data, row=row, existing=True)
            self.assertTrue(form.is_valid(), form.errors)
            form._save_m2m()
        persist.assert_not_called()
        form = self.make_form(
            {**data, "child": SimpleNamespace(pk=5)}, row=self.row, existing=True
        )
        self.assertFalse(form.is_valid())
        form = self.make_form({**data, "type": "formula"}, row=self.row, existing=True)
        self.assertFalse(form.is_valid())

    def test_read_only_and_delete_permissions(self):
        self.user.has_perms.return_value = False
        self.user.has_perm.return_value = False
        form = self.make_form(row=self.row, existing=True)
        self.assertNotIn("pumping_amount_ml", form.initial)
        self.assertTrue(form.fields["simultaneous_pumping"].disabled)
        form = self.make_form(self.values)
        with self.assertRaises(PermissionDenied):
            form.is_valid()
        form = self.make_form({**self.values, "simultaneous_pumping": False})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertFalse(form.write_expression)
        self.user.has_perms.side_effect = [True, False]
        form = self.make_form(
            {**self.values, "simultaneous_pumping": False}, row=self.row, existing=True
        )
        with self.assertRaises(PermissionDenied):
            form.is_valid()

    def test_history_is_permission_aware_and_keeps_units(self):
        self.feeding.model_name = "feeding"
        self.feeding.milk_expression = self.row
        self.assertEqual(len(expression_details(self.feeding, self.user)), 3)
        self.assertEqual(expression_details(self.feeding, None), [])
        self.user.has_perm.return_value = False
        self.assertEqual(expression_details(self.feeding, self.user), [])
        self.user.has_perm.return_value = True
        self.feeding.milk_expression = None
        self.assertEqual(expression_details(self.feeding, self.user), [])
        self.assertEqual(expression_details(SimpleNamespace(), self.user), [])
        self.row.expression_method = ""
        self.assertEqual(expression_details(self.row, self.user), [])
        self.row.expression_method, self.row.amount_unit = "active", ""
        self.assertEqual(len(expression_details(self.row, self.user)), 3)
