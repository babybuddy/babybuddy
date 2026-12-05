"""Unit tests isolate persistence, clocks and notification transport."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS
from uuid import uuid4
from unittest.mock import Mock, patch
from django.test import SimpleTestCase, override_settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError
from countdowns import domain, services, queries, apps
from countdowns.management.commands.process_countdowns import Command

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)


class CountdownUnitTests(SimpleTestCase):
    def setUp(self):
        patch(
            "countdowns.services.audited_update",
            side_effect=lambda query, **values: query.update(**values),
        ).start()
        self.user = Mock(pk=1, is_active=True)
        self.user.has_perm.return_value = True
        self.user.get_username.return_value = "caregiver"
        self.active = patch("countdowns.services.require_active").start()
        self.addCleanup(patch.stopall)

    def test_domain_validation_deadline_and_transitions(self):
        self.assertEqual(domain.preset_values(" Burping ", 20), ("Burping", 1200))
        for reason, minutes in [
            ("", 20),
            ("x" * 256, 20),
            ("x", 0),
            ("x", 1441),
            ("x", True),
            ("x", 1.5),
        ]:
            with self.assertRaises(ValueError):
                domain.preset_values(reason, minutes)
        due = domain.deadline(NOW, 1200)
        self.assertEqual(due, NOW + timedelta(minutes=20))
        self.assertIsNone(domain.terminal_values(NOW, due, NOW))
        self.assertEqual(domain.terminal_values(NOW, due, due)["status"], "completed")
        self.assertEqual(
            domain.terminal_values(NOW, due, NOW, True)["status"], "cancelled"
        )
        with self.assertRaises(ValueError):
            domain.terminal_values(NOW, due, NOW - timedelta(seconds=1))

    @patch("countdowns.services.CountdownPreset")
    def test_preset_permissions_create_update_conflicts(self, model):
        services.save_preset(self.user, "Burping", 20)
        self.assertEqual(
            model.objects.create.call_args.kwargs["duration_seconds"], 1200
        )
        services.save_preset(self.user, "Burping", 15, pk=1, version=1)
        self.assertEqual(
            model.objects.filter.return_value.update.call_args.kwargs[
                "duration_seconds"
            ],
            900,
        )
        model.objects.filter.return_value.update.return_value = 0
        with self.assertRaises(services.Conflict):
            services.save_preset(self.user, "Burping", 15, pk=1)
        with self.assertRaises(ValidationError):
            services.save_preset(self.user, " ", 20)
        self.user.has_perm.return_value = False
        with self.assertRaises(PermissionDenied):
            services.authorize(self.user)

    @patch("countdowns.services.transaction.atomic")
    @patch("countdowns.services.CountdownActivity")
    @patch("countdowns.services.CountdownPreset")
    @patch("countdowns.services.Child")
    @patch("countdowns.services.timezone.now", return_value=NOW)
    def test_start_snapshots_retry_and_conflicts(
        self, clock, child, preset, model, atomic
    ):
        preset.objects.select_for_update.return_value.get.return_value = NS(
            reason="Burping", duration_seconds=1200, active=True
        )
        model.objects.filter.return_value.first.return_value = None
        services.start.__wrapped__(self.user, 1, 2, uuid4())
        values = model.objects.create.call_args.kwargs
        self.assertEqual(values["reason"], "Burping")
        self.assertEqual(values["due_at"], NOW + timedelta(minutes=20))
        saved = NS(created_by_id=1, preset_id=1, child_id=2)
        model.objects.filter.return_value.first.return_value = saved
        self.assertIs(services.start.__wrapped__(self.user, 1, 2, uuid4()), saved)
        with self.assertRaises(services.Conflict):
            services.start.__wrapped__(self.user, 2, 2, uuid4())
        model.objects.filter.return_value.first.return_value = None
        model.objects.create.side_effect = IntegrityError
        model.objects.get.return_value = saved
        self.assertIs(services.start.__wrapped__(self.user, 1, 2, uuid4()), saved)
        with self.assertRaises(services.Conflict):
            services.start.__wrapped__(self.user, 2, 2, uuid4())
        preset.objects.select_for_update.return_value.get.return_value.active = False
        with self.assertRaises(ValidationError):
            services.start.__wrapped__(self.user, 1, 2, uuid4())

    @patch("countdowns.services.transaction.atomic")
    @patch("countdowns.services.CountdownActivity")
    @patch("countdowns.services.CountdownPreset")
    @patch("countdowns.services.Child")
    @patch("countdowns.services.timezone.now", return_value=NOW)
    def test_offline_start_validates_and_preserves_original_instant(
        self, clock, child, preset, model, atomic
    ):
        preset.objects.select_for_update.return_value.get.return_value = NS(
            reason="Care", duration_seconds=300, active=True
        )
        model.objects.filter.return_value.first.return_value = None
        original = NOW - timedelta(hours=2)
        services.start.__wrapped__(self.user, 1, 2, uuid4(), started_at=original)
        self.assertEqual(model.objects.create.call_args.kwargs["started_at"], original)
        self.assertEqual(
            model.objects.create.call_args.kwargs["due_at"],
            original + timedelta(minutes=5),
        )
        for invalid in [NOW + timedelta(seconds=1), NOW.replace(tzinfo=None)]:
            with self.assertRaises(ValidationError):
                services.start.__wrapped__(self.user, 1, 2, uuid4(), started_at=invalid)

    @patch("countdowns.services.timezone.now", return_value=NOW)
    @patch("countdowns.services.finalize")
    @patch("countdowns.services.CountdownActivity")
    def test_offline_cancel_validates_and_preserves_original_instant(
        self, model, finalize, clock
    ):
        start = NOW - timedelta(hours=2)
        model.objects.get.return_value = NS(started_at=start)
        finalize.return_value = NS(status="cancelled")
        original = start + timedelta(minutes=2)
        services.cancel(self.user, 1, cancelled_at=original)
        finalize.assert_called_once_with(1, original, self.user)
        for invalid in [
            NOW + timedelta(seconds=1),
            NOW.replace(tzinfo=None),
            start - timedelta(seconds=1),
        ]:
            with self.assertRaises(ValidationError):
                services.cancel(self.user, 1, cancelled_at=invalid)

    @patch("notifications.services.enqueue", return_value="queued")
    @patch("countdowns.services.CountdownActivity")
    def test_finalize_conditional_transition_and_outbox(self, model, enqueue):
        activity = Mock(
            status="running", started_at=NOW, due_at=NOW + timedelta(minutes=20)
        )
        model.objects.get.return_value = activity
        self.assertIs(services.finalize.__wrapped__(1, NOW), activity)
        activity.status = "completed"
        self.assertIs(services.finalize.__wrapped__(1, NOW), activity)
        activity.status = "running"
        activity.refresh_from_db.side_effect = lambda: setattr(
            activity, "status", "completed"
        )
        services.finalize.__wrapped__(1, NOW + timedelta(minutes=21))
        enqueue.assert_called_once()
        activity.status = "running"
        activity.refresh_from_db.side_effect = lambda: setattr(
            activity, "status", "cancelled"
        )
        services.finalize.__wrapped__(1, NOW + timedelta(seconds=1), self.user)
        self.assertEqual(
            model.objects.filter.return_value.update.call_args.kwargs["cancelled_by"],
            self.user,
        )
        activity.status = "running"
        model.objects.filter.return_value.update.return_value = 0
        services.finalize.__wrapped__(1, NOW + timedelta(minutes=21))
        self.assertEqual(enqueue.call_count, 1)

    @patch("countdowns.services.finalize")
    @patch("countdowns.services.CountdownActivity")
    def test_cancel_notes_and_worker_selection(self, model, finalize):
        finalize.return_value = NS(status="cancelled")
        services.cancel(self.user, 1)
        finalize.return_value.status = "completed"
        with self.assertRaises(services.Conflict):
            services.cancel(self.user, 1)
        services.save_notes(self.user, 1, "Done", 2)
        with self.assertRaises(ValidationError):
            services.save_notes(self.user, 1, "x" * 10001, 2)
        model.objects.filter.return_value.exclude.return_value.update.return_value = 0
        with self.assertRaises(services.Conflict):
            services.save_notes(self.user, 1, "Done", 2)
        model.objects.filter.return_value.order_by.return_value.values_list.return_value = [
            1,
            2,
        ]
        self.assertEqual(services.finish_due(), 2)

    @patch("countdowns.queries.CountdownPreset")
    @patch("countdowns.queries.CountdownActivity")
    def test_read_projection_filters_and_snapshots(self, model, preset):
        activity = NS(
            pk=1,
            preset_id=2,
            child_id=3,
            child="Baby",
            reason="Burping",
            duration_seconds=1200,
            started_at=NOW,
            due_at=NOW + timedelta(minutes=20),
            ended_at=None,
            status="running",
            notes="",
            version=1,
            created_by=None,
        )
        self.assertEqual(queries.activity_data(activity)["elapsed_seconds"], 0)
        activity.ended_at = activity.due_at
        activity.created_by = self.user
        self.assertEqual(queries.activity_data(activity)["elapsed_seconds"], 1200)
        row = NS(pk=2, reason="Burping", duration_seconds=1200, active=True, version=1)
        self.assertEqual(queries.preset_data(row)["minutes"], 20)
        q = model.objects.select_related.return_value
        q.filter.return_value = q
        q.exclude.return_value = q
        q.order_by.return_value = [activity]
        q.count.return_value = 1
        preset.objects.order_by.return_value = [row]
        for status in ("running", "history", "all"):
            result = queries.listing(
                self.user, 3, status, 1, NOW, NOW + timedelta(days=1)
            )
            self.assertEqual(result["total"], 1)
        self.user.has_perm.side_effect = (
            lambda perm: perm != "countdowns.view_countdownpreset"
        )
        self.assertEqual(queries.listing(self.user)["presets"], [])

    @patch("django.contrib.auth.models.Permission")
    @patch("django.contrib.auth.models.Group")
    def test_group_grants_and_signal_registration(self, group, permission):
        permission.objects.filter.return_value = []
        apps.grant_permissions(None)
        self.assertEqual(
            group.objects.filter.return_value.first.return_value.permissions.add.call_count,
            2,
        )
        group.objects.filter.return_value.first.return_value = None
        apps.grant_permissions(None)
        with patch("countdowns.apps.post_migrate") as signal:
            apps.CountdownsConfig("countdowns", __import__("countdowns")).ready()
            signal.connect.assert_called_once()

    @patch(
        "countdowns.management.commands.process_countdowns.time.sleep",
        side_effect=KeyboardInterrupt,
    )
    @patch("countdowns.management.commands.process_countdowns.close_old_connections")
    @patch("countdowns.management.commands.process_countdowns.dispatch")
    @patch("countdowns.management.commands.process_countdowns.finish_due")
    @patch(
        "countdowns.management.commands.process_countdowns.enqueue_diaper_alerts",
        return_value=None,
    )
    def test_command_cycles_and_failure(
        self, diaper_alerts, finish, dispatch, close, sleep
    ):
        cmd = Command()
        parser = Mock()
        cmd.add_arguments(parser)
        cmd.handle(once=True)
        dispatch.assert_called_once()
        with self.assertRaises(KeyboardInterrupt):
            cmd.handle(once=False)
        finish.side_effect = ValueError("test")
        with self.assertRaises(ValueError):
            cmd.handle(once=True)
        with self.assertRaises(KeyboardInterrupt):
            cmd.handle(once=False)
