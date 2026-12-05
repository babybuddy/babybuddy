"""Database and HTTP audit contracts; excluded from unit coverage evidence."""

import json
from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction, DatabaseError
from django.test import TestCase, Client
from django.utils import timezone
from django.db.models import F

from audit.context import audit_context
from audit.models import AuditEvent
from audit.recording import audited_update
from core.models import Child, Note, Tag, AppData
from babybuddy import connected_apps
from babybuddy.connected_app_models import ConnectedApp


class AuditIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            "audit-admin", password="fixture-password", is_staff=True, is_superuser=True
        )
        self.child = Child.objects.create(
            first_name="Test", last_name="Child", birth_date=date(2026, 1, 1)
        )
        self.client.force_login(self.user)
        AuditEvent.objects.all().delete()

    def events(self, resource="core.note"):
        return AuditEvent.objects.filter(resource=resource).order_by("pk")

    def test_create_update_partial_noop_delete_and_historical_identity(self):
        with audit_context(user=self.user):
            note = Note.objects.create(
                child=self.child, note="Before", time=timezone.now()
            )
            note.note = "After"
            note.time += timedelta(hours=1)
            note.save(update_fields=["note"])
            note.refresh_from_db()
            note.save()
            pk = str(note.pk)
            note.delete()
        events = list(self.events())
        self.assertEqual([e.action for e in events], ["created", "updated", "deleted"])
        self.assertEqual(
            events[1].changes, {"note": {"before": "Before", "after": "After"}}
        )
        self.assertEqual(events[2].object_id, pk)
        self.assertEqual(events[0].actor_name, "audit-admin")
        user_id, child_id = str(self.user.pk), str(self.child.pk)
        self.child.delete()
        self.user.delete()
        self.assertEqual(self.events().count(), 3)
        self.assertEqual(self.events().first().actor_id, user_id)
        self.assertEqual(self.events().first().child_id, child_id)

    def test_transaction_and_audit_failure_roll_back_both(self):
        with self.assertRaises(ValueError):
            with transaction.atomic():
                Note.objects.create(
                    child=self.child, note="Rollback", time=timezone.now()
                )
                raise ValueError("abort")
        self.assertFalse(self.events().exists())
        self.assertFalse(Note.objects.exists())
        with patch(
            "audit.recording.write_event", side_effect=DatabaseError("unavailable")
        ):
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    Note.objects.create(
                        child=self.child, note="Rollback", time=timezone.now()
                    )
        self.assertFalse(Note.objects.exists())

    def test_conditional_updates_f_expressions_and_conflict(self):
        from countdowns.models import CountdownPreset

        item = CountdownPreset.objects.create(
            reason="Rest", duration_seconds=60, created_by=self.user
        )
        version = item.version
        with audit_context(user=self.user):
            self.assertEqual(
                audited_update(
                    CountdownPreset.objects.filter(pk=item.pk, version=version),
                    reason="Sleep",
                    version=F("version") + 1,
                ),
                1,
            )
            count = AuditEvent.objects.count()
            self.assertEqual(
                audited_update(
                    CountdownPreset.objects.filter(pk=item.pk, version=version),
                    reason="Stale",
                ),
                0,
            )
        self.assertEqual(AuditEvent.objects.count(), count)
        event = AuditEvent.objects.first()
        self.assertEqual(
            event.changes["version"], {"before": version, "after": version + 1}
        )
        self.assertEqual(event.actor_id, str(self.user.pk))

    def test_tag_and_permission_relationships(self):
        note = Note.objects.create(child=self.child, note="Tags", time=timezone.now())
        tag = Tag.objects.create(name="Home")
        note.tags.add(tag)
        note.tags.clear()
        rows = self.events().filter(action="relations.changed")
        self.assertEqual(rows.count(), 2)
        self.assertEqual(rows.first().changes["core.tagged"]["after"], [tag.pk])
        self.assertEqual(rows.last().changes["core.tagged"]["after"], [])
        group = Group.objects.create(name="Test group")
        self.user.groups.add(group)
        self.user.groups.remove(group)
        self.assertEqual(
            AuditEvent.objects.filter(
                resource="auth.user", action="relations.changed"
            ).count(),
            2,
        )

    def test_login_failed_logout_are_recorded_without_credentials(self):
        self.client.logout()
        response = self.client.post(
            "/api/v2/session/login/",
            json.dumps({"username": "audit-admin", "password": "wrong-fixture"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)
        response = self.client.post(
            "/api/v2/session/login/",
            json.dumps({"username": "audit-admin", "password": "fixture-password"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.post("/api/v2/session/logout/").status_code, 200)
        self.assertEqual(
            list(AuditEvent.objects.order_by("pk").values_list("action", flat=True)),
            ["logout", "login.failed", "login", "logout"],
        )
        self.assertNotIn("fixture-password", str(list(AuditEvent.objects.values())))
        self.assertNotIn("wrong-fixture", str(list(AuditEvent.objects.values())))

    def test_connected_app_lifecycle_and_token_actor(self):
        result = self.client.post(
            "/api/v2/connected-apps/",
            '{"name":"Test phone"}',
            content_type="application/json",
        ).json()
        app_id, key = result["app"]["id"], result["key"]
        anonymous = Client()
        response = anonymous.post(
            "/api/notes/",
            {
                "child": self.child.pk,
                "note": "From phone",
                "time": timezone.now().isoformat(),
            },
            HTTP_AUTHORIZATION="Token " + key,
        )
        self.assertEqual(response.status_code, 201, response.content)
        event = self.events().get(action="created")
        self.assertEqual(event.actor_id, str(self.user.pk))
        self.assertEqual(event.source, "connected_app")
        self.assertEqual(event.app_name, "Test phone")
        for suffix, payload in (
            ("rename", {"name": "Renamed"}),
            ("replace", {}),
            ("revoke", {}),
            ("revoke", {}),
        ):
            response = self.client.post(
                f"/api/v2/connected-apps/{app_id}/{suffix}/",
                json.dumps(payload),
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200)
        events = self.events("babybuddy.connectedapp")
        self.assertEqual(
            list(events.values_list("action", flat=True)),
            ["app.connected", "updated", "app.token_replaced", "app.revoked"],
        )
        serialized = str(list(AuditEvent.objects.values()))
        self.assertNotIn(key, serialized)
        self.assertNotIn(ConnectedApp.objects.get(pk=app_id).token_digest, serialized)

    def test_password_and_opaque_values_are_redacted_and_noop_is_ignored(self):
        self.user.set_password("new-fixture-password")
        self.user.save(update_fields=["password"])
        change = self.events("auth.user").get()
        self.assertEqual(
            change.changes, {"password_changed": {"before": None, "after": True}}
        )
        appdata = AppData.objects.create(
            child=self.child, app="test", key="private", value={"api_key": "secret"}
        )
        appdata.value = {"api_key": "new-secret"}
        appdata.save()
        appdata.save()
        events = self.events("core.appdata")
        self.assertEqual(events.count(), 2)
        self.assertEqual(
            events.last().changes, {"value_changed": {"before": None, "after": True}}
        )
        self.assertNotIn("secret", str(list(events.values())))

    def test_read_only_admin_api_filters_and_pagination(self):
        with audit_context(user=self.user):
            for n in range(27):
                Note.objects.create(child=self.child, note=str(n), time=timezone.now())
        response = self.client.get(
            "/api/v2/audit/",
            {
                "resource": "core.note",
                "actor": "audit-admin",
                "child_id": str(self.child.pk),
                "action": "created",
                "since": "2026-01-01",
                "until": "2099-01-01",
            },
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(response.json()["count"], 27)
        self.assertEqual(len(response.json()["events"]), 25)
        second = self.client.get("/api/v2/audit/?resource=core.note&page=2").json()
        self.assertEqual(len(second["events"]), 2)
        self.assertEqual(
            self.client.get(
                "/api/v2/audit/?resource=core.note&object_id=999999"
            ).json()["count"],
            0,
        )
        self.assertEqual(self.client.get("/api/v2/audit/?page=0").status_code, 422)
        self.assertEqual(
            self.client.get("/api/v2/audit/?since=invalid").status_code, 422
        )
        for method in ("post", "put", "delete"):
            self.assertEqual(
                getattr(self.client, method)("/api/v2/audit/").status_code, 405
            )
        ordinary = get_user_model().objects.create_user("caregiver")
        self.client.force_login(ordinary)
        self.assertEqual(self.client.get("/api/v2/audit/").status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get("/api/v2/audit/").status_code, 401)

    def test_cascade_deletion_captures_child_and_dependent_entries(self):
        note = Note.objects.create(
            child=self.child, note="Cascade", time=timezone.now()
        )
        pk = str(note.pk)
        child_id = str(self.child.pk)
        self.child.delete()
        event = self.events().get(action="deleted")
        self.assertEqual(event.object_id, pk)
        self.assertEqual(event.child_id, child_id)
        self.assertEqual(event.changes["note"]["before"], "Cascade")

    def test_paired_session_is_attributed_and_cannot_read_audit(self):
        from babybuddy.connected_sessions import SESSION_KEY, establish
        from django.test import RequestFactory
        from django.contrib.sessions.middleware import SessionMiddleware

        item = connected_apps.create_app(self.user, "Phone", "http://testserver", {})
        request = RequestFactory().post("/api/v2/session/connect/")
        SessionMiddleware(lambda request: None).process_request(request)
        establish(request, item["key"])
        event = AuditEvent.objects.filter(action="login").first()
        self.assertEqual(event.source, "connected_app")
        self.assertEqual(event.app_name, "Phone")
        session = self.client.session
        session[SESSION_KEY] = request.session[SESSION_KEY]
        session.save()
        self.assertEqual(self.client.get("/api/v2/audit/").status_code, 403)
