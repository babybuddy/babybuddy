from datetime import date
from unittest.mock import patch
from django.test import SimpleTestCase
from core.forms import ChildForm
from core.models import Child
from dashboard.workspace.form_projection import project_form


class ChildIntervalUnitTests(SimpleTestCase):
    def form(self, **values):
        return ChildForm(
            data={"first_name": "Example", "birth_date": "2026-01-01", **values}
        )

    def validate(self, form):
        with (
            patch.object(Child, "validate_constraints"),
            patch.object(Child, "validate_unique"),
        ):
            return form.is_valid()

    def test_modes_normalize_inactive_values_and_require_the_active_field(self):
        for mode, field, other in [
            ("interval", "diaper_interval_minutes", "diaper_daily_target"),
            ("target", "diaper_daily_target", "diaper_interval_minutes"),
        ]:
            with self.subTest(mode=mode):
                form = self.form(diaper_interval_mode=mode, **{field: 8, other: 10})
                self.assertTrue(self.validate(form), form.errors)
                self.assertEqual(form.cleaned_data[field], 8)
                self.assertIsNone(form.cleaned_data[other])
                form = self.form(diaper_interval_mode=mode)
                self.assertFalse(self.validate(form))
                self.assertIn(field, form.errors)
        form = self.form(
            diaper_interval_mode="off",
            diaper_daily_target=8,
            diaper_interval_minutes=60,
        )
        self.assertTrue(self.validate(form), form.errors)
        self.assertIsNone(form.cleaned_data["diaper_daily_target"])
        self.assertIsNone(form.cleaned_data["diaper_interval_minutes"])

    def test_optional_legacy_values_validation_and_invalid_modes(self):
        self.assertTrue(self.validate(self.form()))
        form = self.form(diaper_daily_target=8, diaper_interval_minutes=60)
        self.assertFalse(self.validate(form))
        self.assertIn("diaper_daily_target", form.errors)
        for field in (
            "feeding_interval_minutes",
            "diaper_interval_minutes",
            "diaper_daily_target",
        ):
            for value in (0, -1, "1.5", "invalid"):
                form = self.form(**{field: value})
                self.assertFalse(self.validate(form))
                self.assertIn(field, form.errors)
        self.assertFalse(self.validate(self.form(diaper_interval_mode="invalid")))
        form = self.form(diaper_interval_mode="target", diaper_daily_target="invalid")
        self.assertFalse(self.validate(form))

    def test_saved_modes_and_profile_projection(self):
        for values, expected in [
            ({}, "off"),
            ({"diaper_interval_minutes": 180}, "interval"),
            ({"diaper_daily_target": 8}, "target"),
        ]:
            form = ChildForm(
                instance=Child(
                    first_name="Example", birth_date=date(2026, 1, 1), **values
                )
            )
            self.assertEqual(form.initial["diaper_interval_mode"], expected)
            fields = {row["name"]: row for row in project_form(form)}
            self.assertEqual(fields["diaper_interval_mode"]["type"], "radio")
            self.assertEqual(fields["diaper_daily_target"]["type"], "number")
            self.assertEqual(fields["feeding_interval_minutes"]["min"], "1")

    def test_migration_adds_optional_fields_and_constraints_without_replacing_data(
        self,
    ):
        from importlib import import_module
        from django.db import migrations

        migration = import_module(
            "core.migrations.0047_child_activity_intervals"
        ).Migration
        fields = [
            op for op in migration.operations if isinstance(op, migrations.AddField)
        ]
        self.assertEqual(len(fields), 3)
        self.assertTrue(all(op.field.null and op.field.blank for op in fields))
        self.assertEqual(
            sum(
                isinstance(op, migrations.AddConstraint) for op in migration.operations
            ),
            4,
        )
