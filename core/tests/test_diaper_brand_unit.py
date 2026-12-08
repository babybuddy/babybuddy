"""Brand preference rules and form behavior without database access."""

from copy import deepcopy
from datetime import date
from unittest import TestCase
from unittest.mock import patch
from django.core.exceptions import ValidationError
from django.utils.translation import override
from core.models import Child
from core.forms import ChildForm
from core.diaper_inventory import SIZE_IDS
from core.diaper_brand_limits import valid_limits, custom_reference
from core.diaper_brand_validation import validate_limits
from core.diaper_size_forecast import forecast


def limits():
    return {size: {"min_kg": None, "max_kg": 7} for size in SIZE_IDS}


def payload(**changes):
    data = {
        "first_name": "Preview",
        "birth_date": "2026-01-01",
        "diaper_interval_mode": "off",
        "diaper_limit_mode": "custom",
        "diaper_brand": "Package reference",
    }
    for size in SIZE_IDS:
        data[f"diaper_{size}_min_kg"] = "3.25"
        data[f"diaper_{size}_max_kg"] = "7.5"
    return data | changes


class BrandUnitTests(TestCase):
    def test_migration_keeps_existing_children_on_defaults(self):
        from importlib import import_module

        migration = import_module(
            "core.migrations.0063_child_diaper_brand_limits"
        ).Migration
        self.assertEqual(
            [op.field.get_default() for op in migration.operations], ["", {}]
        )

    def test_validation_and_custom_reference(self):
        self.assertTrue(valid_limits({}))
        self.assertTrue(valid_limits(limits()))
        validate_limits(limits())
        for invalid in [
            [],
            {"size_01": {}},
            {s: [] for s in SIZE_IDS},
            {s: {"min_kg": 0} for s in SIZE_IDS},
        ]:
            self.assertFalse(valid_limits(invalid))
        for low, high in [
            (True, 4),
            ("3", 4),
            (-1, 4),
            (0, 0),
            (4, 4),
            (5, 4),
            (None, float("nan")),
            (None, float("inf")),
            (None, 10**1000),
        ]:
            value = limits() | {"size_01": {"min_kg": low, "max_kg": high}}
            with self.subTest(low=low, high=str(high)[:20]):
                with self.assertRaises(ValidationError):
                    validate_limits(value)
        self.assertIsNone(custom_reference("size_03", "", {}))
        self.assertIsNone(custom_reference("unknown", "", limits()))
        self.assertIsNone(custom_reference("size_03", "", {"size_03": {}}))
        reference = custom_reference("size_03", "Brand", limits())
        self.assertEqual(
            reference,
            {
                "min_kg": None,
                "max_kg": 7,
                "kind": "custom",
                "brand": "Brand",
                "sources": [],
                "checked_on": "",
            },
        )

    def test_forecast_uses_custom_upper_bound(self):
        value = limits()
        value["size_03"]["max_kg"] = 8
        ref = custom_reference("size_03", "Brand", value)
        result = forecast(
            [("2026-11-25", 6), ("2026-12-05", 6.5)],
            "size_03",
            date(2026, 12, 5),
            reference=ref,
        )
        self.assertEqual(result["days_until_change"], 30)
        self.assertEqual(result["reference"]["brand"], "Brand")
        ref["max_kg"] = None
        self.assertEqual(
            forecast(
                [("2026-11-25", 6), ("2026-12-05", 6.5)],
                "size_03",
                date(2026, 12, 5),
                reference=ref,
            )["status"],
            "no_upper_bound",
        )

    def form(self, data=None, instance=None):
        instance = instance or Child()
        # Model constraints/unique checks are persistence boundaries.
        self.addCleanup(patch.stopall)
        patch.object(instance, "validate_constraints").start()
        patch.object(instance, "validate_unique").start()
        return ChildForm(data, instance=instance)

    def test_initial_fields_grouping_and_localization(self):
        with override("pt-br"):
            form = self.form()
            self.assertEqual(form.initial["diaper_limit_mode"], "default")
            self.assertEqual(form.initial["diaper_size_03_max_kg"], 7)
            self.assertIn("RN", str(form.fields["diaper_size_01_max_kg"].label))
            self.assertIn('value="4,25"', str(form["diaper_size_03_min_kg"]))
            self.assertIn('type="text"', str(form["diaper_size_03_min_kg"]))
        self.assertEqual(len(form.diaper_brand_fields), 16)
        self.assertNotIn("diaper_brand", [f.name for f in form.profile_fields])
        form = self.form(instance=Child(diaper_size_limits=limits()))
        self.assertEqual(form.initial["diaper_limit_mode"], "custom")

    def test_custom_save_and_open_bounds(self):
        form = self.form(payload(diaper_size_07_min_kg="", diaper_size_07_max_kg=""))
        self.assertTrue(form.is_valid(), form.errors)
        child = form.save(commit=False)
        self.assertEqual(child.diaper_brand, "Package reference")
        self.assertEqual(
            child.diaper_size_limits["size_03"], {"min_kg": 3.25, "max_kg": 7.5}
        )
        self.assertEqual(
            child.diaper_size_limits["size_07"], {"min_kg": None, "max_kg": None}
        )
        with override("pt-br"):
            form = self.form(payload(diaper_size_01_min_kg="3,25"))
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(
                form.instance.diaper_size_limits["size_01"]["min_kg"], 3.25
            )

    def test_legacy_omission_and_reset(self):
        child = Child(diaper_brand="Keep", diaper_size_limits=limits())
        data = payload()
        del data["diaper_limit_mode"]
        form = self.form(data, child)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save(commit=False).diaper_brand, "Keep")
        self.assertEqual(child.diaper_size_limits, limits())
        form = self.form(
            payload(diaper_limit_mode="default", diaper_size_03_max_kg="invalid"), child
        )
        self.assertTrue(form.is_valid(), form.errors)
        child = form.save(commit=False)
        self.assertEqual(child.diaper_brand, "")
        self.assertEqual(child.diaper_size_limits, {})

    def test_invalid_values_do_not_replace_limits(self):
        for change in [
            {"diaper_limit_mode": ""},
            {"diaper_limit_mode": "bad"},
            {"diaper_size_01_max_kg": "0"},
            {"diaper_size_01_max_kg": "3"},
            {"diaper_size_01_min_kg": "-1"},
            {"diaper_size_01_min_kg": "invalid"},
            {"diaper_brand": "x" * 121},
        ]:
            child = Child(diaper_size_limits=deepcopy(limits()))
            form = self.form(payload(**change), child)
            self.assertFalse(form.is_valid())
            self.assertEqual(child.diaper_size_limits, limits())
