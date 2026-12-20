from datetime import datetime, time, timezone
from importlib import import_module
from unittest.mock import Mock, patch
from django.test import SimpleTestCase
from django.core.exceptions import PermissionDenied
from custom_activities import schedules as s
from custom_activities.domain import ActivityConflict, InvalidActivity


class ScheduleTests(SimpleTestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 21, 11, tzinfo=timezone.utc)
        self.user = Mock()
        self.row = Mock(
            pk=2,
            paused=False,
            definition_id=5,
            zone="America/Sao_Paulo",
            weekdays=[0, 4],
            at=time(8),
            version=1,
        )
        for model in (
            s.WeeklySchedule,
            s.ScheduledOccurrence,
            s.ActivityDefinition,
            s.ActivityRevision,
            s.services.Child,
        ):
            self.enterContext(patch.object(model, "objects"))
        self.enterContext(patch.object(s.services, "require_active"))
        self.enterContext(patch.object(s.timezone, "now", return_value=self.now))
        s.WeeklySchedule.objects.select_for_update.return_value.get.return_value = (
            self.row
        )

    def test_agenda(self):
        s.WeeklySchedule.objects.filter.return_value = [self.row]
        decisions = s.ScheduledOccurrence.objects.filter.return_value.values_list
        decisions.return_value = []
        self.assertTrue(s.agenda(self.user, 1)[0]["today"])
        decisions.return_value = [(2, self.now.date())]
        self.assertEqual(s.agenda(self.user, 1)[0]["planned_at"].weekday(), 4)
        self.row.paused = True
        self.assertIsNone(s.agenda(self.user, 1)[0]["planned_at"])
        self.user.has_perm.return_value = False
        with self.assertRaises(PermissionDenied):
            s.agenda(self.user, 1)

    def test_save(self):
        import_module("custom_activities.migrations.0002_weekly_schedule")
        with self.assertRaises(InvalidActivity):
            s.zone_for("Invalid/Unknown")
        manager = s.WeeklySchedule.objects
        manager.filter.return_value.first.return_value = None
        args = (self.user, 1, 5, [4, 0, 0], "08:00", "UTC")
        s.save.__wrapped__(*args, 0)
        self.assertEqual(
            manager.update_or_create.call_args.kwargs["defaults"]["weekdays"], [0, 4]
        )
        with self.assertRaises(ActivityConflict):
            s.save.__wrapped__(*args, 1)

    def test_decision(self):
        args = (self.user, 1, 5, 1, self.now)
        handle = s.handle.__wrapped__
        with self.assertRaises(ActivityConflict):
            handle(*args[:4], self.now.replace(hour=12), "skip")
        obj = Mock(entry_id=None)
        create = s.ScheduledOccurrence.objects.get_or_create
        create.return_value = (obj, True)
        self.assertIsNone(handle(*args, "skip"))
        with patch.object(s.services, "start", return_value={"id": 9}) as start:
            self.assertEqual(handle(*args, "start"), 9)
            create.return_value = (obj, False)
            self.assertEqual(handle(*args, "start"), 9)
            start.assert_called_once()
            with self.assertRaises(ActivityConflict):
                handle(*args, "skip")
