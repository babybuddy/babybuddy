"""Real session, routing, permissions and persistence checks."""

from datetime import timedelta
from uuid import uuid4
from django.contrib.auth.models import User, Permission
from django.test import TestCase, Client
from django.utils import timezone
from core.models import Child
from custom_activities.models import ActivityEntry


class CustomActivityApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser("activities", password="test-only")
        self.child = Child.objects.create(
            first_name="Test", last_name="Child", birth_date="2026-01-01"
        )
        self.client.force_login(self.user)

    def post(self, path, data):
        return self.client.post(
            "/api/v2/custom-activities/" + path + "/",
            data=data,
            content_type="application/json",
        )

    def setup_activity(self):
        category = self.post("catalog/categories", {"name": "Movement"}).json()
        area = self.post("catalog/areas", {"name": "Motor"}).json()
        data = {
            "name": "Ball",
            "category_id": category["id"],
            "area_ids": [area["id"]],
            "fields": [
                {
                    "id": "enjoyed",
                    "label": "Enjoyed?",
                    "kind": "boolean",
                    "required": True,
                }
            ],
        }
        response = self.post("definitions", data)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json(), data

    def test_checklist_is_specific_to_each_entry(self):
        activity, data = self.setup_activity()
        data["fields"] = [
            {"id": key, "label": key, "kind": "task"} for key in ("First", "Second")
        ]
        revision = self.post(
            f"definitions/{activity['id']}", data | {"version": 1}
        ).json()

        def begin():
            return self.post(
                "start",
                {
                    "child_id": self.child.pk,
                    "revision_id": revision["revision_id"],
                    "started_at": timezone.now().isoformat(),
                    "request_id": str(uuid4()),
                },
            ).json()

        entry = begin()
        finished = self.post(
            f"entries/{entry['id']}/finish",
            {
                "version": 1,
                "ended_at": timezone.now().isoformat(),
                "answers": {"First": True},
            },
        ).json()
        self.assertEqual(finished["answers"], {"First": True, "Second": False})
        self.assertEqual(begin()["answers"], {})

    def test_full_flow_replay_and_historical_revision(self):
        activity, data = self.setup_activity()
        started = (timezone.now() - timedelta(minutes=20)).isoformat()
        payload = {
            "child_id": self.child.pk,
            "revision_id": activity["revision_id"],
            "started_at": started,
            "request_id": str(uuid4()),
        }
        first = self.post("start", payload)
        self.assertEqual(first.status_code, 200, first.content)
        entry = first.json()
        self.assertEqual(self.post("start", payload).json()["id"], entry["id"])
        self.assertEqual(
            self.post("start", payload | {"child_id": 999}).status_code, 409
        )
        self.assertEqual(
            self.post(
                "definitions/" + str(activity["id"]),
                data | {"name": "New ball", "version": 1},
            ).status_code,
            200,
        )
        values = {
            "ended_at": timezone.now().isoformat(),
            "version": 1,
            "notes": "Played",
            "answers": {"enjoyed": False},
        }
        self.assertEqual(
            self.post(
                f"entries/{entry['id']}/finish", values | {"answers": {}}
            ).status_code,
            422,
        )
        response = self.post(f"entries/{entry['id']}/finish", values)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertGreaterEqual(response.json()["duration_seconds"], 1200)
        self.assertEqual(
            self.post(f"entries/{entry['id']}/finish", values).json()["id"], entry["id"]
        )
        self.assertEqual(
            self.post(
                f"entries/{entry['id']}/finish", values | {"notes": "Changed"}
            ).status_code,
            409,
        )
        self.assertEqual(ActivityEntry.objects.count(), 1)
        result = self.client.get(
            f"/api/v2/custom-activities/entries/?child_id={self.child.pk}&status=completed"
        ).json()
        self.assertEqual(result["items"][0]["name"], "Ball")
        self.assertEqual(result["items"][0]["answers"], {"enjoyed": False})

    def test_auth_csrf_permissions_and_direct_access(self):
        self.client.logout()
        self.assertEqual(self.client.get("/api/v2/custom-activities/").status_code, 401)
        reader = User.objects.create_user("reader", password="test-only")
        self.client.force_login(reader)
        self.assertEqual(self.client.get("/api/v2/custom-activities/").status_code, 403)
        self.assertEqual(
            self.post("catalog/categories", {"name": "Denied"}).status_code, 403
        )
        reader.user_permissions.add(
            Permission.objects.get(
                codename="view_activitycategory",
                content_type__app_label="custom_activities",
            )
        )
        self.assertEqual(self.client.get("/api/v2/custom-activities/").status_code, 200)
        self.assertEqual(
            self.client.get("/api/v2/custom-activities/entries/").status_code, 403
        )
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(
            csrf.post(
                "/api/v2/custom-activities/catalog/categories/",
                data={"name": "Denied"},
                content_type="application/json",
            ).status_code,
            403,
        )

    def test_schema_archive_version_and_name_constraints(self):
        row = self.post("catalog/categories", {"name": "Movement"}).json()
        self.assertEqual(
            self.post("catalog/categories", {"name": " MOVEMENT "}).status_code, 409
        )
        self.assertEqual(
            self.post(
                "catalog/categories", {"name": "Other", "icon": "arbitrary-svg"}
            ).status_code,
            422,
        )
        self.assertEqual(
            self.post(
                "catalog/categories/" + str(row["id"]),
                {"name": "Movement", "archived": True, "version": 1},
            ).status_code,
            200,
        )
        self.assertEqual(
            self.post(
                "catalog/categories/" + str(row["id"]),
                {"name": "Changed", "version": 1},
            ).status_code,
            409,
        )
        self.assertEqual(
            self.post(
                "definitions", {"name": "Ball", "category_id": row["id"]}
            ).status_code,
            422,
        )
        self.assertEqual(
            self.post("definitions", {"name": "Ball", "category_id": 999}).status_code,
            404,
        )

    def test_valid_session_csrf_can_create_and_capability_is_exposed(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        csrf = client.get("/api/v2/session/").json()["csrf_token"]
        response = client.post(
            "/api/v2/custom-activities/catalog/areas/",
            data={"name": "Motor"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(
            client.get("/api/v2/workspace/").json()["can_custom_activities"]
        )
