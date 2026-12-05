"""Use case unit tests with persistence and clock boundaries replaced."""

from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase
from custom_activities import services as s
from custom_activities.domain import ActivityConflict
from api_v2.custom_activities import DefinitionInput


class ActivityServiceTests(SimpleTestCase):
    def setUp(self):
        self.user = Mock(pk=8)
        self.user.has_perm.return_value = True
        self.now = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
        self.patches = [
            patch(
                "audit.recording.audited_update",
                side_effect=lambda query, **values: query.update(**values),
            ),
            patch.object(s, "require_active"),
            patch.object(s.transaction, "atomic", side_effect=lambda: nullcontext()),
            patch.object(s.timezone, "now", return_value=self.now),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)
        self.managers = {}
        for model in (*s.MODELS.values(), s.ActivityRevision, s.Child):
            p = patch.object(model, "objects")
            self.managers[model] = p.start()
            self.addCleanup(p.stop)
        self.category = SimpleNamespace(
            pk=1,
            name="Movement",
            description="",
            icon="movement",
            archived=False,
            version=1,
        )
        self.area = SimpleNamespace(
            pk=2, name="Motor", description="", icon="", archived=False, version=1
        )
        self.definition = SimpleNamespace(
            pk=3,
            category=self.category,
            category_id=1,
            name="Ball",
            version=1,
            archived=False,
        )
        self.revision = SimpleNamespace(
            pk=4,
            definition=self.definition,
            definition_id=3,
            number=1,
            name="Ball",
            category=self.category,
            category_id=1,
            category_name="Movement",
            fields=[],
            guidance={},
            area_snapshot=[{"id": 2, "name": "Motor"}],
            areas=Mock(),
        )
        self.entry = SimpleNamespace(
            pk=5,
            revision=self.revision,
            revision_id=4,
            child_id=6,
            child="Test Child",
            created_by_id=8,
            started_at=self.now - timedelta(minutes=20),
            ended_at=None,
            notes="",
            answers={},
            version=1,
        )
        self.payload = DefinitionInput(
            name="Ball", category_id=1, area_ids=[2]
        ).model_dump()
        self.managers[s.ActivityCategory].get.return_value = self.category
        self.managers[s.DevelopmentArea].filter.return_value = [self.area]
        self.managers[s.ActivityDefinition].create.return_value = self.definition
        self.managers[s.ActivityRevision].create.return_value = self.revision
        self.managers[s.ActivityDefinition].get.return_value = self.definition
        self.managers[s.ActivityRevision].get.return_value = self.revision

    def test_permissions_require_active_account_and_child_access(self):
        self.assertTrue(s.capabilities(self.user)["entries"]["view"])
        self.user.has_perm.side_effect = lambda name: name != "core.view_child"
        self.assertFalse(s.capabilities(self.user)["entries"]["view"])
        with self.assertRaises(PermissionDenied):
            s.require(self.user, "entries", "view")
        s.require_active.assert_called()

    def test_catalog_filters_by_permission_and_serializes_revisions(self):
        for model, row in (
            (s.ActivityCategory, self.category),
            (s.DevelopmentArea, self.area),
        ):
            self.managers[model].order_by.return_value = [row]
        self.managers[
            s.ActivityRevision
        ].filter.return_value.select_related.return_value.order_by.return_value = [
            self.revision
        ]
        data = s.catalog(self.user)
        self.assertEqual(data["definitions"][0]["revision_id"], 4)
        self.assertEqual(len(data["areas"]), 1)
        self.user.has_perm.side_effect = (
            lambda name: name == "custom_activities.view_activitycategory"
        )
        data = s.catalog(self.user)
        self.assertEqual(data["definitions"], [])
        self.assertEqual(data["areas"], [])
        self.user.has_perm.side_effect = lambda name: False
        with self.assertRaises(PermissionDenied):
            s.catalog(self.user)

    def test_classification_creation_and_versioned_update(self):
        values = {
            "name": " Movement ",
            "description": "",
            "icon": "movement",
            "archived": False,
            "version": 1,
        }
        self.managers[s.ActivityCategory].create.return_value = self.category
        self.assertEqual(
            s.save_classification(self.user, "categories", values)["id"], 1
        )
        self.assertEqual(
            self.managers[s.ActivityCategory].create.call_args.kwargs["name_key"],
            "movement",
        )
        self.category.refresh_from_db = Mock()
        self.assertEqual(
            s.save_classification(self.user, "categories", values, 1)["name"],
            "Movement",
        )
        self.category.refresh_from_db.assert_called_once()
        self.managers[s.ActivityCategory].filter.return_value.update.return_value = 0
        with self.assertRaises(ActivityConflict):
            s.save_classification(self.user, "categories", values, 1)

    def test_definition_creation_snapshot_and_area_validation(self):
        result = s.save_definition(self.user, self.payload)
        self.assertEqual(result["areas"], [{"id": 2, "name": "Motor"}])
        self.revision.areas.set.assert_called_once_with([self.area])
        self.assertEqual(
            self.managers[s.ActivityRevision].create.call_args.kwargs["fields"], []
        )
        self.managers[s.DevelopmentArea].filter.return_value = []
        with self.assertRaises(ValidationError):
            s.save_definition(self.user, self.payload)

    def test_definition_archived_relations_and_revision_updates(self):
        self.category.archived = True
        with self.assertRaises(ValidationError):
            s.save_definition(self.user, self.payload)
        self.category.archived = False
        self.area.archived = True
        with self.assertRaises(ValidationError):
            s.save_definition(self.user, self.payload)
        self.definition.refresh_from_db = Mock()
        self.assertEqual(s.save_definition(self.user, self.payload, 3)["id"], 3)
        self.category.archived = True
        self.assertEqual(s.save_definition(self.user, self.payload, 3)["id"], 3)

    def test_records_filters_pagination_and_duration(self):
        query = Mock()
        query.filter.return_value = query
        query.__getitem__ = Mock(return_value=[self.entry])
        query.count.return_value = 42
        self.managers[
            s.ActivityEntry
        ].select_related.return_value.order_by.return_value = query
        data = s.records(self.user, 6, 2, "completed", 3)
        self.assertEqual(data["total"], 42)
        query.__getitem__.assert_called_once_with(slice(30, 60))
        self.assertIsNone(data["items"][0]["duration_seconds"])
        self.entry.ended_at = self.now
        self.assertEqual(s.records(self.user)["items"][0]["duration_seconds"], 1200)

    def start_values(self):
        return {
            "request_id": uuid4(),
            "revision_id": 4,
            "child_id": 6,
            "started_at": self.entry.started_at,
        }

    def test_start_creates_running_realization(self):
        self.managers[s.ActivityEntry].filter.return_value.first.return_value = None
        self.managers[
            s.ActivityRevision
        ].select_related.return_value.get.return_value = self.revision
        self.managers[s.ActivityEntry].create.return_value = self.entry
        self.assertEqual(s.start(self.user, self.start_values())["id"], 5)
        self.managers[s.Child].get.assert_called_once_with(pk=6)
        self.definition.archived = True
        with self.assertRaises(ActivityConflict):
            s.start(self.user, self.start_values())
        self.definition.archived = False
        self.definition.version = 2
        with self.assertRaises(ActivityConflict):
            s.start(self.user, self.start_values())

    def test_start_retry_is_bound_to_user_child_revision_and_time(self):
        self.managers[s.ActivityEntry].filter.return_value.first.return_value = (
            self.entry
        )
        self.assertEqual(s.start(self.user, self.start_values())["id"], 5)
        for key, value in [
            ("child_id", 7),
            ("revision_id", 9),
            ("started_at", self.now),
        ]:
            with self.subTest(key=key), self.assertRaises(ActivityConflict):
                s.start(self.user, self.start_values() | {key: value})
        self.entry.created_by_id = 9
        with self.assertRaises(ActivityConflict):
            s.start(self.user, self.start_values())
        self.managers[s.ActivityEntry].create.assert_not_called()

    def test_finish_updates_then_returns_idempotent_result(self):
        self.managers[s.ActivityEntry].select_related.return_value.get.return_value = (
            self.entry
        )

        def refresh():
            self.entry.ended_at = self.now
            self.entry.notes = "Done"
            self.entry.version = 2

        self.entry.refresh_from_db = Mock(side_effect=refresh)
        values = {"ended_at": self.now, "notes": "Done", "answers": {}, "version": 1}
        self.assertEqual(s.finish(self.user, 5, values)["duration_seconds"], 1200)
        self.assertEqual(s.finish(self.user, 5, values)["version"], 2)
        self.managers[s.ActivityEntry].filter.return_value.update.assert_called_once()
        with self.assertRaises(ActivityConflict):
            s.finish(self.user, 5, values | {"notes": "Different"})
