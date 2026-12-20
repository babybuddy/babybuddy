"""Database verification; deliberately excluded from the unit coverage run."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from core.models import Child
from custom_activities.models import (
    ActivityCategory,
    ActivityDefinition,
    ActivityEntry,
    ActivityRevision,
    DevelopmentArea,
)


class ActivityPersistenceTests(TestCase):
    def setUp(self):
        self.category = ActivityCategory.objects.create(
            name="Movement", name_key="movement"
        )
        self.area = DevelopmentArea.objects.create(
            name="Gross motor", name_key="gross motor"
        )
        self.definition = ActivityDefinition.objects.create(
            category=self.category, name="Ball play", name_key="ball play"
        )
        self.revision = ActivityRevision.objects.create(
            definition=self.definition,
            number=1,
            category=self.category,
            name="Ball play",
            category_name="Movement",
            area_snapshot=[{"id": self.area.pk, "name": "Gross motor"}],
        )
        self.revision.areas.add(self.area)
        self.child = Child.objects.create(
            first_name="Test", last_name="Child", birth_date="2026-01-01"
        )
        self.started = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)

    def entry(self, **kwargs):
        return ActivityEntry.objects.create(
            revision=self.revision,
            child=self.child,
            request_id=uuid4(),
            started_at=self.started,
            **kwargs,
        )

    def test_running_then_completed_and_repeated_records(self):
        first = self.entry()
        self.assertIsNone(first.ended_at)
        first.ended_at = self.started + timedelta(minutes=20)
        first.save(update_fields=["ended_at"])
        second = self.entry()
        self.assertNotEqual(first.pk, second.pk)
        self.assertEqual(ActivityEntry.objects.count(), 2)
        first.refresh_from_db()
        self.assertEqual(first.ended_at - first.started_at, timedelta(minutes=20))

    def test_negative_interval_and_replayed_request_are_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.entry(ended_at=self.started - timedelta(seconds=1))
        first = self.entry()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ActivityEntry.objects.create(
                revision=self.revision,
                child=self.child,
                request_id=first.request_id,
                started_at=self.started,
            )

    def test_referenced_catalog_cannot_be_deleted(self):
        entry = self.entry()
        for obj in (self.category, self.definition, self.revision):
            with self.assertRaises(ProtectedError):
                obj.delete()
        self.assertTrue(ActivityEntry.objects.filter(pk=entry.pk).exists())

    def test_renaming_catalog_preserves_recorded_snapshot(self):
        entry = self.entry()
        self.definition.name = "New name"
        self.definition.save(update_fields=["name"])
        self.area.name = "New area"
        self.area.save(update_fields=["name"])
        entry.refresh_from_db()
        self.assertEqual(entry.revision.name, "Ball play")
        self.assertEqual(entry.revision.area_snapshot[0]["name"], "Gross motor")

    def test_duplicate_category_name_and_revision_are_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            ActivityDefinition.objects.create(
                category=self.category, name="BALL PLAY", name_key="ball play"
            )
        with self.assertRaises(IntegrityError), transaction.atomic():
            ActivityRevision.objects.create(
                definition=self.definition,
                number=1,
                category=self.category,
                name="Ball play",
                category_name="Movement",
            )

    def test_weekly_activity_shared_decision(self):
        from django.contrib.auth import get_user_model
        from unittest.mock import patch
        from custom_activities import schedules
        from custom_activities.domain import ActivityConflict

        user = get_user_model().objects.create_superuser(
            "weekly", "weekly@example.org", "test"
        )
        other = get_user_model().objects.create_superuser(
            "second", "second@example.org", "test"
        )
        args = (self.child.pk, self.definition.pk)
        with patch(
            "custom_activities.schedules.timezone.now", return_value=self.started
        ):
            schedules.save(user, *args, [0, 4], "08:00", "America/Sao_Paulo", 0)
            slot = schedules.agenda(user, self.child.pk)[0]["planned_at"]
            self.assertEqual(slot.hour, 8)
            self.assertFalse(ActivityEntry.objects.exists())
            first = schedules.handle(user, *args, 1, slot, "start")
            self.assertEqual(first, schedules.handle(other, *args, 1, slot, "start"))
            self.assertEqual(ActivityEntry.objects.get().started_at, self.started)
            with self.assertRaises(ActivityConflict):
                schedules.handle(other, *args, 1, slot, "skip")
            friday = schedules.agenda(other, self.child.pk)[0]["planned_at"]
            self.assertEqual(friday.weekday(), 4)
        with patch("custom_activities.schedules.timezone.now", return_value=friday):
            schedules.handle(other, *args, 1, friday, "skip")
            self.assertEqual(
                schedules.agenda(user, self.child.pk)[0]["planned_at"].weekday(), 0
            )
            self.assertEqual(ActivityEntry.objects.count(), 1)
