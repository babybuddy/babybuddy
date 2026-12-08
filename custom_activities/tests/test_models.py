"""Schema contracts inspected without persistence."""

from importlib import import_module
from django.db import models
from django.test import SimpleTestCase
from custom_activities.models import (
    ActivityCategory,
    ActivityDefinition,
    ActivityEntry,
    ActivityRevision,
    DevelopmentArea,
)


class ActivitySchemaTests(SimpleTestCase):
    def test_catalog_and_area_are_independent_editable_resources(self):
        for model in (ActivityCategory, DevelopmentArea):
            self.assertTrue(model._meta.get_field("name_key").unique)
            self.assertFalse(model().archived)
            self.assertEqual(model().version, 1)
        self.assertEqual(
            ActivityCategory._meta.default_permissions,
            ("add", "change", "delete", "view"),
        )

    def test_history_references_are_protected(self):
        for model, field in (
            (ActivityDefinition, "category"),
            (ActivityRevision, "category"),
            (ActivityRevision, "definition"),
            (ActivityEntry, "revision"),
        ):
            self.assertIs(
                model._meta.get_field(field).remote_field.on_delete, models.PROTECT
            )
        self.assertIs(
            ActivityEntry._meta.get_field("child").remote_field.on_delete,
            models.CASCADE,
        )
        self.assertIs(
            ActivityEntry._meta.get_field("created_by").remote_field.on_delete,
            models.SET_NULL,
        )

    def test_running_records_and_snapshot_defaults_are_independent(self):
        first, second = ActivityRevision(), ActivityRevision()
        first.fields.append({"id": "one"})
        first.guidance["goal"] = "Example"
        self.assertEqual(second.fields, [])
        self.assertEqual(second.guidance, {})
        self.assertEqual(second.area_snapshot, [])
        record = ActivityEntry()
        self.assertIsNone(record.ended_at)
        self.assertEqual(record.answers, {})
        self.assertTrue(ActivityEntry._meta.get_field("request_id").unique)

    def test_initial_migration_contains_persistence_guards(self):
        migration = import_module("custom_activities.migrations.0001_initial").Migration
        constraints = {
            operation.constraint.name
            for operation in migration.operations
            if hasattr(operation, "constraint")
        }
        self.assertEqual(
            constraints,
            {
                "custom_activity_category_name",
                "custom_activity_revision_number",
                "custom_activity_ordered_times",
            },
        )
        self.assertIn(
            ("core", "0048_child_growth_reference_sex"), migration.dependencies
        )
