"""Breast-side units with persistence isolated at its boundary."""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from django.db import models as django_models
from core import models
from core.breast_side import last_breast, pumping_total, SideError
from core.breast_side_models import normalize
from core.breast_side_import import BreastSideImportMixin
from core.breast_side_forms import PumpingAdminForm
from dashboard.breast_side import latest_breast, side_details
from api.serializers import (
    PumpingSerializer,
    FeedingSerializer,
    CoreModelWithDurationSerializer,
)


class BreastSideUnitTests(SimpleTestCase):
    def test_feeding_combinations(self):
        for method, side, expected in [
            ("left breast", None, "left"),
            ("right breast", "", "right"),
            ("both breasts", None, None),
            ("both breasts", "right", "right"),
            ("bottle", None, None),
            ("left breast", "left", "left"),
        ]:
            self.assertEqual(last_breast(method, side), expected)
        for method, side in [
            ("left breast", "right"),
            ("right breast", "left"),
            ("bottle", "right"),
            ("self fed", "left"),
            ("both breasts", "invalid"),
        ]:
            with self.assertRaises(SideError):
                last_breast(method, side)

    def test_pumping_totals(self):
        for amount, left, right, total in [
            (100, None, None, 100),
            (None, 40, 60, 100),
            (9, 0, 2, 2),
            (0, 0.1, 0.2, 0.1 + 0.2),
        ]:
            self.assertEqual(pumping_total(amount, left, right), total)
        for left, right in [
            (None, 1),
            (1, None),
            (-1, 2),
            (1, -2),
            (0, 0),
            (float("inf"), 1),
            (1, float("nan")),
            (1e308, 1e308),
        ]:
            with self.assertRaises(SideError):
                pumping_total(1, left, right)

    def test_breastfeeding_has_duration_without_measured_amount(self):
        for method in ("left breast", "right breast", "both breasts"):
            row = models.Feeding(method=method, amount=120, amount_kind="volume")
            normalize(row)
            self.assertIsNone(row.amount)
            self.assertEqual(row.amount_kind, "")
        row = models.Feeding(method="bottle", amount=120, amount_kind="volume")
        normalize(row)
        self.assertEqual(row.amount, 120)
        self.assertEqual(row.amount_kind, "volume")

    def test_formula_and_fortified_milk_only_accept_volume(self):
        for kind in ("formula", "fortified breast milk"):
            row = models.Feeding(
                type=kind, method="bottle", amount=10, amount_kind="weight"
            )
            with self.assertRaises(ValidationError):
                normalize(row)
            row.amount_kind = "volume"
            normalize(row)
            self.assertEqual(row.amount, 10)

    def test_normalize_validation(self):
        feeding = models.Feeding(method="left breast")
        normalize(feeding)
        self.assertEqual(feeding.last_breast, "left")
        feeding.last_breast = "right"
        with self.assertRaises(ValidationError) as error:
            normalize(feeding)
        self.assertIn("last_breast", error.exception.message_dict)
        pumping = models.Pumping(left_amount=40, right_amount=60)
        normalize(pumping)
        self.assertEqual(pumping.amount, 100)

    @patch.object(django_models.Model, "save")
    def test_model_save_and_partial_update(self, save):
        row = models.Pumping(amount=1, left_amount=40, right_amount=60)
        row.save(update_fields=["left_amount"])
        self.assertEqual(row.amount, 100)
        self.assertEqual(
            save.call_args.kwargs["update_fields"],
            {"amount", "left_amount", "right_amount"},
        )
        row.left_amount = -1
        row.save(update_fields=["notes"])
        self.assertEqual(save.call_args.kwargs["update_fields"], ["notes"])
        row = models.Feeding(method="right breast")
        row.save()
        self.assertEqual(row.last_breast, "right")
        row.save(update_fields=["method"])
        self.assertEqual(
            save.call_args.kwargs["update_fields"],
            {"method", "last_breast", "amount", "amount_kind"},
        )
        row.save(update_fields=[])

    @patch("core.models.validate_unique_period")
    @patch("core.models.validate_duration")
    @patch("core.models.validate_time")
    @patch.object(models.Feeding.objects, "filter")
    @patch.object(models.Pumping.objects, "filter")
    def test_model_clean(self, *mocks):
        row = models.Feeding(method="left breast")
        row.clean()
        self.assertEqual(row.last_breast, "left")
        row = models.Pumping(left_amount=40, right_amount=60)
        row.clean()
        self.assertEqual(row.amount, 100)

    def test_form_modes_and_errors(self):
        cases = [
            (
                {"amount_mode": "sides", "left_amount": 40, "right_amount": 60},
                100,
                None,
            ),
            (
                {
                    "amount_mode": "total",
                    "amount": 5,
                    "left_amount": 2,
                    "right_amount": 3,
                },
                5,
                None,
            ),
            ({"amount": 5}, 5, None),
            ({"amount_mode": "sides", "left_amount": 0, "right_amount": 2}, 2, None),
            ({"amount_mode": "sides", "left_amount": 2}, None, "right_amount"),
            ({"amount_mode": "sides"}, None, "left_amount"),
            ({"amount_mode": "total"}, None, "amount"),
            (
                {"amount_mode": "sides", "left_amount": -1, "right_amount": 2},
                None,
                "left_amount",
            ),
        ]
        for data, total, error in cases:
            with self.subTest(data=data):
                form = PumpingAdminForm(
                    data={
                        "start": "2026-01-01T10:00:00Z",
                        "end": "2026-01-01T10:10:00Z",
                        **data,
                    }
                )
                form.fields["child"].required = False
                # Exercise real field and form cleaning without ModelForm ORM checks.
                form._errors = {}
                form.cleaned_data = {}
                form._clean_fields()
                form._clean_form()
                with (
                    patch("core.models.validate_unique_period"),
                    patch.object(django_models.Model, "validate_constraints"),
                    patch("core.models.validate_time"),
                    patch("core.models.validate_duration"),
                ):
                    form._post_clean()
                if error:
                    self.assertIn(error, form.errors)
                else:
                    self.assertFalse(form.errors)
                    self.assertEqual(form.cleaned_data["amount"], total)
        form = PumpingAdminForm(instance=models.Pumping(left_amount=0, right_amount=3))
        self.assertEqual(form.initial["amount_mode"], "sides")

    @patch.object(
        CoreModelWithDurationSerializer, "validate", side_effect=lambda attrs: attrs
    )
    def test_legacy_serializer_policy(self, validate):
        serializer = PumpingSerializer(
            instance=models.Pumping(left_amount=40, right_amount=60)
        )
        self.assertEqual(
            serializer.validate({"amount": 70}),
            {"amount": 70, "left_amount": None, "right_amount": None},
        )
        self.assertEqual(serializer.validate({"notes": "note"}), {"notes": "note"})
        serializer = FeedingSerializer(
            instance=models.Feeding(method="both breasts", last_breast="right")
        )
        self.assertEqual(serializer.validate({"method": "bottle"})["last_breast"], None)
        self.assertNotIn("last_breast", serializer.validate({"method": "both breasts"}))
        self.assertNotIn("last_breast", serializer.validate({"notes": "note"}))
        self.assertIsNone(
            FeedingSerializer().validate({"method": "left breast"})["last_breast"]
        )

    def test_import_policy(self):
        class Base:
            def before_import_row(self, row, **kwargs):
                return row

        class Resource(BreastSideImportMixin, Base):
            pass

        for data, expected in [
            ({"amount": 7}, {"amount": 7, "left_amount": None, "right_amount": None}),
            (
                {"method": "both breasts"},
                {"method": "both breasts", "last_breast": None},
            ),
            ({"notes": "note"}, {"notes": "note"}),
            (
                {"amount": 100, "left_amount": 40, "right_amount": 60},
                {"amount": 100, "left_amount": 40, "right_amount": 60},
            ),
        ]:
            self.assertEqual(Resource().before_import_row(data), expected)

    @patch.object(models.Feeding.objects, "filter")
    def test_latest_summary(self, query):
        user = Mock()
        user.has_perm.return_value = False
        self.assertIsNone(latest_breast(user, 7))
        query.assert_not_called()
        user.has_perm.return_value = True
        query.return_value.order_by.return_value.first.return_value = None
        self.assertEqual(
            latest_breast(user, 7), {"feeding_id": None, "end": None, "side": None}
        )
        row = models.Feeding(
            pk=3, method="both breasts", end=datetime(2026, 1, 1, tzinfo=timezone.utc)
        )
        query.return_value.order_by.return_value.first.return_value = row
        self.assertIsNone(latest_breast(user, 7)["side"])
        query.return_value.order_by.assert_called_with("-end", "-pk")
        row.method = "left breast"
        self.assertEqual(latest_breast(user, 7)["side"], "left")

    def test_details(self):
        self.assertEqual(
            side_details(models.Feeding(method="both breasts"))[0]["value"], "Unknown"
        )
        self.assertEqual(
            side_details(models.Feeding(method="left breast"))[0]["value"],
            "Left breast",
        )
        self.assertEqual(side_details(models.Feeding(method="bottle")), [])
        self.assertEqual(side_details(models.Child()), [])
        self.assertEqual(side_details(models.Pumping(amount=1))[0]["value"], "Unknown")
        with self.settings(USE_THOUSAND_SEPARATOR=False):
            from django.utils.translation import override

            with override("pt-br"):
                self.assertEqual(
                    side_details(models.Pumping(left_amount=0.5, right_amount=0))[0][
                        "value"
                    ],
                    "0,5",
                )

    def test_legacy_unilateral_form_initial_and_child_access(self):
        from django import forms
        from core.breast_side_forms import FeedingFields
        from dashboard.workspace.catalog import allowed, RESOURCES

        class FeedingTestForm(FeedingFields, forms.ModelForm):
            class Meta:
                model = models.Feeding
                fields = ["method", "last_breast"]

        form = FeedingTestForm(instance=models.Feeding(pk=1, method="left breast"))
        self.assertEqual(form.initial["last_breast"], "left")
        form = FeedingTestForm()
        self.assertNotIn("last_breast", form.initial)
        user = Mock()
        user.has_perm.side_effect = lambda perm: perm != "core.view_child"
        for resource in RESOURCES:
            if resource.kind in ("pumping", "feedings"):
                for action in ("view", "add", "change", "delete"):
                    self.assertFalse(allowed(user, resource, action))
