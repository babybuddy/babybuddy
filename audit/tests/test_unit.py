"""Audit unit tests with persistence, request and clock boundaries isolated."""

import importlib
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock, MagicMock, patch

from django.contrib.auth.models import User, Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import F
from django.http import HttpResponse
from django.test import SimpleTestCase, RequestFactory
from django.utils.translation import override

from audit import context, domain, recording, signals, queries
from audit.models import AuditEvent
from audit.middleware import AuditMiddleware
from core.models import Child, Feeding, Note, AppData
from babybuddy.connected_app_models import ConnectedApp
from api_v2 import audit as api


def user():
    return SimpleNamespace(
        pk=7,
        is_authenticated=True,
        is_active=True,
        is_staff=True,
        get_username=lambda: "parent",
        settings=SimpleNamespace(access_expired=False),
    )


class AuditUnitTests(SimpleTestCase):
    def setUp(self):
        self.user = user()
        self.request = RequestFactory().post("/api/v2/audit/")
        self.request.user = self.user
        self.request.session = {}

    def test_context_is_nested_reset_after_failure_and_does_not_copy_secrets(self):
        self.assertEqual(context.attribution()["source"], "system")
        with context.audit_context(user=self.user, source="import"):
            self.assertEqual(context.attribution()["actor_name"], "parent")
            with self.assertRaises(ValueError):
                with context.audit_context(request=self.request):
                    self.request.audit_app = SimpleNamespace(
                        pk=4, name="Phone", token_digest="secret"
                    )
                    self.assertEqual(context.attribution()["app_id"], "4")
                    self.assertNotIn("secret", str(context.attribution()))
                    raise ValueError()
            self.assertEqual(context.attribution()["source"], "import")
        self.assertEqual(context.attribution()["actor_id"], "")
        self.request.path_info = "/api/notes/"
        del self.request.audit_app
        self.assertEqual(context.attribution(request=self.request)["source"], "api")
        self.request.user = SimpleNamespace(is_authenticated=False)
        self.assertEqual(context.attribution(request=self.request)["actor_id"], "")

    def test_diff_and_snapshot_keep_types_and_omit_unknown_fields(self):
        self.assertEqual(
            domain.changes_between({"x": 1, "null": None}, {"x": 1, "new": 0}),
            {"new": {"before": None, "after": 0}},
        )
        child = Child(
            pk=3,
            first_name="Test",
            birth_date=date(2026, 1, 1),
            picture="children/test.jpg",
        )
        result = recording.snapshot(child)
        self.assertEqual(result["birth_date"], "2026-01-01")
        self.assertEqual(result["picture"], "children/test.jpg")
        feeding = Feeding(child_id=3, duration=timedelta(seconds=60))
        self.assertEqual(recording.snapshot(feeding)["duration"], 60)
        app = ConnectedApp(user_id=7, name="Phone", token_digest="never-copy")
        self.assertNotIn("token_digest", recording.snapshot(app))
        self.assertEqual(recording.child_identity(child), "3")
        self.assertEqual(recording.child_identity(feeding), "3")
        self.assertEqual(recording.child_identity(app), "")
        attachment = SimpleNamespace(
            _meta=SimpleNamespace(label_lower="core.noteattachment"),
            note_id=1,
            note=SimpleNamespace(child_id=3),
        )
        self.assertEqual(recording.child_identity(attachment), "3")

    def test_choice_labels_are_translated_without_replacing_historical_values(self):
        field = Feeding._meta.get_field("type")
        first, second = list(field.flatchoices)[:2]
        values = {"before": first[0], "after": second[0]}
        with override("pt-br"):
            result = queries.describe_change("core.feeding", "type", values)
            self.assertEqual(result["before_label"], str(first[1]))
            self.assertEqual(result["after_label"], str(second[1]))
        self.assertEqual(result["before"], first[0])
        result = queries.describe_change(
            "removed.model", "field", {"before": [], "after": {}}
        )
        self.assertNotIn("before_label", result)

    @patch.object(recording.AuditEvent, "objects")
    def test_writer_persists_only_explicit_data(self, manager):
        with context.audit_context(user=self.user):
            recording.write_event(
                "created",
                "core.note",
                2,
                changes={"note": {"before": None, "after": "Text"}},
            )
        call = manager.using.return_value.create.call_args.kwargs
        self.assertEqual(call["actor_id"], "7")
        self.assertEqual(call["object_id"], "2")
        self.assertEqual(call["child_id"], "")
        recording.write_event("login.failed", "auth.user")
        self.assertEqual(
            manager.using.return_value.create.call_args.kwargs["changes"], {}
        )

    @patch("audit.recording.write_event")
    def test_changes_skip_noop_and_redact_rotation_and_password(self, write):
        instance = Note(pk=1, child_id=2, note="B")
        recording.record_change(
            instance, {"note": "B"}, {"note": "B"}, action="updated", using="default"
        )
        write.assert_not_called()
        recording.record_change(
            instance, {"note": "A"}, {"note": "B"}, action="updated", using="default"
        )
        self.assertEqual(write.call_args.kwargs["child_id"], "2")
        recording.record_change(instance, {}, {}, action="deleted", using="default")
        self.assertEqual(write.call_args.args[0], "deleted")
        app = ConnectedApp(pk=1, name="Phone", token_digest="new")
        old = ConnectedApp(pk=1, token_digest="old")
        recording.record_change(
            app, {}, {}, action="updated", using="default", previous=old
        )
        self.assertEqual(write.call_args.args[0], "app.token_replaced")
        self.assertEqual(
            write.call_args.kwargs["changes"],
            {"credential_changed": {"before": None, "after": True}},
        )
        recording.record_change(
            app, {}, {"name": "Phone"}, action="created", using="default"
        )
        self.assertEqual(write.call_args.args[0], "app.connected")
        recording.record_change(
            app,
            {"revoked_at": None},
            {"revoked_at": "now"},
            action="updated",
            using="default",
        )
        self.assertEqual(write.call_args.args[0], "app.revoked")
        new, old = User(password="new"), User(password="old")
        recording.record_change(
            new, {}, {}, action="updated", using="default", previous=old
        )
        self.assertEqual(
            write.call_args.kwargs["changes"],
            {"password_changed": {"before": None, "after": True}},
        )

    @patch("audit.recording.connections")
    def test_previous_snapshot_locks_only_in_transaction(self, connections):
        sender = Mock()
        for atomic in (False, True):
            connections.__getitem__.return_value.in_atomic_block = atomic
            recording.previous_instance(sender, 1, "other")
        sender._default_manager.using.assert_called_with("other")
        sender._default_manager.using.return_value.select_for_update.assert_called_once()

    @patch("audit.recording.transaction.atomic")
    @patch("audit.recording.record_change")
    def test_conditional_update_retains_query_and_reads_persisted_values(
        self, record, atomic
    ):
        query = MagicMock(db="default")
        before, after = Note(pk=2, child_id=3, note="A"), Note(
            pk=2, child_id=3, note="B"
        )
        query.select_for_update.return_value = [before]
        query.model._default_manager.using.return_value.get.return_value = after
        query.update.return_value = 1
        self.assertEqual(recording.audited_update(query, note="B"), 1)
        query.update.assert_called_once_with(note="B")
        self.assertEqual(record.call_args.args[1]["note"], "A")
        self.assertEqual(record.call_args.args[2]["note"], "B")
        query.select_for_update.return_value = []
        query.update.return_value = 0
        record.reset_mock()
        self.assertEqual(recording.audited_update(query, note="C"), 0)
        record.assert_not_called()

    @patch("audit.signals.previous_instance")
    @patch("audit.signals.record_change")
    def test_save_delete_signal_adapters_handle_raw_and_persisted_fields(
        self, record, previous
    ):
        instance = Note(pk=1, child_id=2, note="after")
        sender = Mock()
        before = Note(pk=1, child_id=2, note="before")
        previous.return_value = before
        signals.before_save(sender, instance, raw=True)
        previous.assert_not_called()
        signals.before_save(sender, instance)
        sender._default_manager.using.return_value.get.return_value = instance
        signals.after_save(sender, instance, False, raw=True)
        record.assert_not_called()
        signals.after_save(sender, instance, False)
        self.assertEqual(record.call_args.args[1]["note"], "before")
        self.assertNotIn("_audit_previous", instance.__dict__)
        new = Note(child_id=2)
        signals.before_save(sender, new)
        sender._default_manager.using.return_value.get.return_value = new
        signals.after_save(sender, new, True)
        self.assertEqual(record.call_args.args[1], {})
        signals.before_delete(sender, instance)
        self.assertEqual(record.call_args.kwargs["action"], "deleted")

    @patch("audit.signals.write_event")
    def test_access_signals_do_not_record_credentials(self, write):
        signals.login_event(None, self.request, self.user)
        self.assertEqual(write.call_args.args[0], "login")
        signals.logout_event(None, self.request, self.user)
        self.assertEqual(write.call_args.args[0], "logout")
        write.reset_mock()
        signals.logout_event(None, self.request, None)
        write.assert_not_called()
        signals.failed_login_event(
            None, {"username": "untrusted", "password": "never-copy"}, self.request
        )
        self.assertEqual(write.call_args.args[0], "login.failed")
        self.assertNotIn("never-copy", str(write.call_args))

    @patch("audit.middleware.transaction")
    def test_middleware_mutations_errors_and_public_reads(self, transaction):
        def response(request):
            self.assertEqual(context.attribution()["actor_name"], "parent")
            return HttpResponse(status=500)

        self.assertEqual(AuditMiddleware(response)(self.request).status_code, 500)
        transaction.set_rollback.assert_called_once_with(True)
        self.assertEqual(context.attribution()["actor_id"], "")
        transaction.reset_mock()
        self.request.method = "GET"
        AuditMiddleware(response)(self.request)
        transaction.atomic.assert_not_called()
        self.request.method = "POST"
        AuditMiddleware(lambda request: HttpResponse(status=403))(self.request)
        transaction.set_rollback.assert_not_called()

    def test_authorization_and_schema_migration(self):
        queries.require_administrator(self.user)
        for field in ("is_authenticated", "is_staff", "is_active"):
            setattr(self.user, field, False)
            with self.assertRaises(PermissionDenied):
                queries.require_administrator(self.user)
            setattr(self.user, field, True)
        with self.assertRaises(PermissionDenied):
            queries.require_administrator(self.user, True)
        self.user.settings.access_expired = True
        with self.assertRaises(PermissionDenied):
            queries.require_administrator(self.user)
        migration = importlib.import_module("audit.migrations.0001_initial")
        self.assertEqual(migration.Migration.operations[0].name, "AuditEvent")
        self.assertEqual(AuditEvent._meta.default_permissions, ("view",))
        self.assertFalse(any(field.is_relation for field in AuditEvent._meta.fields))

    @patch.object(AuditEvent, "objects")
    def test_query_filters_pagination_validation_and_localized_projection(
        self, manager
    ):
        query = manager.all.return_value
        query.filter.return_value = query
        query.count.return_value = 26
        event = AuditEvent(
            pk=1,
            occurred_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
            action="updated",
            resource="core.note",
            object_id="3",
            changes={"note": {"before": "A", "after": "B"}},
        )
        query.__getitem__.return_value = [event]
        result = queries.list_events(
            self.user,
            page=2,
            actor="parent",
            child_id="2",
            action="updated",
            resource="core.note",
            object_id="3",
            since=date(2026, 1, 1),
            until=date(2026, 12, 1),
        )
        self.assertEqual(result["pages"], 2)
        query.__getitem__.assert_called_with(slice(25, 50))
        self.assertEqual(result["events"][0]["changes"][0]["before"], "A")
        for filters in (
            {"page": 0},
            {"action": "bad"},
            {"since": date(2026, 2, 1), "until": date(2026, 1, 1)},
        ):
            with self.assertRaises(ValidationError):
                queries.list_events(self.user, **filters)
        manager.reset_mock()
        self.user.is_staff = False
        with self.assertRaises(PermissionDenied):
            queries.list_events(self.user)
        manager.all.assert_not_called()
        with override("pt-br"):
            self.assertEqual(queries.describe(event)["action_label"], "Atualizado")
            self.assertEqual(
                queries.field_description("auth.user", "password_changed"),
                ("Senha alterada", "BooleanField"),
            )
        self.assertEqual(
            queries.field_description("missing.model", "unknown")[1], "JSONField"
        )
        self.assertEqual(
            queries.field_description("core.note", "unknown")[1], "JSONField"
        )
        event.resource = "removed.model"
        self.assertEqual(queries.describe(event)["resource_label"], "removed.model")

    @patch("api_v2.audit.list_events")
    def test_api_forwards_filters_and_disables_cache(self, query):
        query.return_value = {"events": []}
        response = api.index(self.request, page=2, actor="parent")
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(query.call_args.kwargs["page"], 2)
        self.assertFalse(query.call_args.kwargs["app_session"])
        self.request.session["connected_app"] = {"id": 1}
        api.index(self.request)
        self.assertTrue(query.call_args.kwargs["app_session"])

    @patch("audit.signals.write_event")
    def test_relations_capture_add_remove_clear_and_ignore_untracked(self, write):
        sender = MagicMock()
        owner = SimpleNamespace(related_model=User, attname="user_id", is_relation=True)
        other = SimpleNamespace(
            related_model=Group, attname="group_id", is_relation=True
        )
        sender._meta.fields = [owner, other]
        sender._meta.label_lower = "auth.user_groups"
        query = sender._default_manager.using.return_value.filter.return_value
        query.values_list.return_value = [2]
        instance = User(pk=1)
        for action, ids, expected in (
            ("pre_add", {3}, [2, 3]),
            ("pre_remove", {2}, []),
            ("pre_clear", None, []),
        ):
            signals.relations(sender, instance, action, False, Group, ids, "default")
            self.assertEqual(
                write.call_args.kwargs["changes"]["auth.user_groups"]["after"], expected
            )
        write.reset_mock()
        signals.relations(sender, instance, "post_add", False, Group, {3}, "default")
        signals.relations(sender, instance, "pre_add", False, Group, {2}, "default")
        signals.relations(sender, AuditEvent(), "pre_add", False, Group, {2}, "default")
        sender._meta.fields = []
        signals.relations(sender, instance, "pre_add", False, Group, {2}, "default")
        write.assert_not_called()
        sender._meta.label_lower = "core.tagged"
        with patch("django.contrib.contenttypes.models.ContentType.objects") as types:
            types.db_manager.return_value.get_for_model.return_value.pk = 9
            signals.relations(
                sender, Note(pk=1, child_id=4), "pre_add", False, Group, {3}, "default"
            )
        self.assertEqual(write.call_args.kwargs["child_id"], "4")
