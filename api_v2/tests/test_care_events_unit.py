"""SSE transport, invalidation and authentication without database access."""

from types import SimpleNamespace
from unittest.mock import Mock, patch
from django.core.exceptions import PermissionDenied
from django.test import SimpleTestCase
from ninja.errors import HttpError
from api_v2 import care_events as events
from core import care_changes as changes
from api_v2.dashboard import SessionOutput


class CareEventsUnitTests(SimpleTestCase):
    def test_capability_schema(self):
        self.assertTrue(SessionOutput.model_fields["care_events_supported"].default)

    def test_commit_and_raw_fixture(self):
        sender = SimpleNamespace(_meta=SimpleNamespace(model_name="feeding"))
        with (
            patch.object(changes.transaction, "on_commit") as commit,
            patch.object(changes.CareChangeRevision, "objects") as manager,
        ):
            changes.changed(sender, Mock(), raw=True)
            commit.assert_not_called()
            changes.changed(sender, Mock(), using="replica")
            commit.call_args.args[0]()
            manager.using.assert_called_once_with("replica")
            self.assertEqual(
                manager.using.return_value.update_or_create.call_args.kwargs[
                    "resource"
                ],
                "feeding",
            )

    def test_connects_both_signals(self):
        with (
            patch.object(changes.apps, "get_model") as model,
            patch.object(changes.post_save, "connect") as save,
            patch.object(changes.post_delete, "connect") as delete,
        ):
            changes.connect()
            self.assertEqual(model.call_count, 4)
            self.assertEqual(save.call_count, 4)
            self.assertEqual(delete.call_count, 4)

    def test_revision_auth_binding_and_permissions(self):
        session = {events.SESSION_KEY: {"id": 4, "digest": "hash"}}
        user = Mock(is_authenticated=True, pk=3)
        user.has_perm.side_effect = lambda p: p.endswith("child")
        with (
            patch.object(events, "import_module") as module,
            patch.object(events, "get_user", return_value=user),
            patch.object(events, "require_access") as access,
            patch.object(events.ConnectedApp, "objects") as apps,
            patch.object(events.CareChangeRevision, "objects") as markers,
        ):
            module.return_value.SessionStore.return_value = session
            query = markers.filter.return_value.order_by.return_value.values_list
            query.return_value = [("child", "revision")]
            first = events.current_revision("session")
            self.assertEqual(len(first), 64)
            markers.filter.assert_called_with(resource__in=("child",))
            apps.filter.return_value.exists.return_value = False
            with self.assertRaises(PermissionDenied):
                events.current_revision("session")
            session[events.SESSION_KEY] = "malformed"
            with self.assertRaises(PermissionDenied):
                events.current_revision("session")
            session.clear()
            self.assertEqual(events.current_revision("session"), first)
            query.return_value = [("child", "new")]
            self.assertNotEqual(events.current_revision("session"), first)
            access.side_effect = PermissionDenied
            with self.assertRaises(PermissionDenied):
                events.current_revision("session")
            user.is_authenticated = False
            with self.assertRaises(PermissionDenied):
                events.current_revision("session")

    @patch.object(events, "close_old_connections")
    def test_stream_change_ready_heartbeat_revocation_and_cleanup(self, close):
        sleep = Mock()
        frames = list(
            events.stream(
                "key", "a", read=Mock(side_effect=["a", "a", "b"]), sleep=sleep, ticks=3
            )
        )
        self.assertIn("event: ready", frames[0])
        self.assertEqual(frames[1], ": heartbeat\n\n")
        self.assertIn("id: b\nevent: change", frames[2])
        self.assertEqual(sleep.call_count, 3)
        frames = list(
            events.stream(
                "key", "", read=Mock(side_effect=PermissionDenied), sleep=sleep
            )
        )
        self.assertIn("auth-expired", frames[0])
        stream = events.stream("key", "", read=Mock(return_value="a"), sleep=sleep)
        next(stream)
        before = close.call_count
        stream.close()
        self.assertEqual(close.call_count, before + 1)
        with self.assertRaises(RuntimeError):
            list(events.stream("key", "", read=Mock(side_effect=RuntimeError)))

    @patch.object(events, "require_access")
    @patch.object(events, "_slots")
    def test_http_headers_capacity_and_cleanup(self, slots, access):
        request = SimpleNamespace(
            user=Mock(),
            session=SimpleNamespace(session_key="s"),
            headers={"Last-Event-ID": "x"},
        )
        response = events.events(request)
        self.assertEqual(response["X-Accel-Buffering"], "no")
        self.assertEqual(response["Content-Type"], "text/event-stream")
        self.assertIn("no-store", response["Cache-Control"])
        response.close()
        slots.release.assert_called_once()
        slots.acquire.return_value = False
        with self.assertRaises(HttpError) as error:
            events.events(request)
        self.assertEqual(error.exception.status_code, 429)
        access.side_effect = PermissionDenied
        with self.assertRaises(HttpError) as error:
            events.events(request)
        self.assertEqual(error.exception.status_code, 403)
        access.side_effect = None
        slots.acquire.return_value = True
        with patch.object(events, "StreamingHttpResponse", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                events.events(request)
        self.assertEqual(slots.release.call_count, 2)

    def test_migration_adds_only_revision_table(self):
        from importlib import import_module
        from django.db.migrations.state import ProjectState, ModelState
        from django.db import models

        migration = import_module("core.migrations.0057_carechangerevision").Migration(
            "0057", "core"
        )
        before = ProjectState()
        before.add_model(
            ModelState("core", "Existing", [("id", models.AutoField(primary_key=True))])
        )
        after = migration.mutate_state(before)
        self.assertEqual(set(before.models), {("core", "existing")})
        self.assertEqual(
            set(after.models), {("core", "existing"), ("core", "carechangerevision")}
        )
        self.assertEqual(
            after.models[("core", "existing")], before.models[("core", "existing")]
        )
        self.assertEqual(
            after.models[("core", "carechangerevision")].options["default_permissions"],
            (),
        )
