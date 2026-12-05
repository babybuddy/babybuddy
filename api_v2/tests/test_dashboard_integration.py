from datetime import date, timedelta
import tempfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import IntegrityError
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from babybuddy.local_snapshot import restore_snapshot
from core.models import Child, Feeding, Tag


class DashboardIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "dashboard-test", password="test-password"
        )
        self.child = Child.objects.create(
            first_name="Baby", birth_date=date(2026, 1, 1)
        )
        self.client = Client(enforce_csrf_checks=True)

    def test_login_csrf_dashboard_and_logout(self):
        response = self.client.get("/api/v2/session/")
        csrf = response.json()["csrf_token"]
        credentials = {"username": self.user.username, "password": "test-password"}
        self.assertEqual(
            self.client.post(
                "/api/v2/session/login/", credentials, content_type="application/json"
            ).status_code,
            403,
        )
        response = self.client.post(
            "/api/v2/session/login/",
            credentials,
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(response.status_code, 200)
        csrf = response.json()["csrf_token"]
        response = self.client.get("/api/v2/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["children"][0]["id"], self.child.pk)
        self.assertEqual(
            self.client.get("/api/v2/dashboard/?child_id=999").status_code, 404
        )
        self.assertEqual(
            self.client.post(
                "/api/v2/session/logout/", {}, content_type="application/json"
            ).status_code,
            403,
        )
        response = self.client.post(
            "/api/v2/session/logout/",
            {},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["username"])
        self.assertEqual(self.client.get("/api/v2/dashboard/").status_code, 401)

    def test_permissions_and_expired_accounts_do_not_leak_records(self):
        user = get_user_model().objects.create_user("reader", password="test-password")
        self.client.force_login(user)
        self.assertEqual(self.client.get("/api/v2/dashboard/").status_code, 403)
        user.user_permissions.add(Permission.objects.get(codename="view_child"))
        response = self.client.get("/api/v2/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["categories"], [])
        user.settings.access_expires = timezone.now() - timedelta(seconds=1)
        user.settings.save()
        self.assertEqual(self.client.get("/api/v2/dashboard/").status_code, 401)


class SnapshotIntegrationTests(TestCase):
    def test_restore_preserves_relationships_and_rolls_back_on_failure(self):
        user = get_user_model().objects.create_user("importer")
        snapshot = {
            "resources": {
                "children": [
                    {"id": 101, "first_name": "Baby", "birth_date": "2026-01-01"}
                ],
                "tags": [
                    {
                        "name": "Care",
                        "slug": "care",
                        "color": "#abcdef",
                        "last_used": "2026-01-02T10:20:00Z",
                    }
                ],
                "feedings": [
                    {
                        "id": 102,
                        "child": 101,
                        "start": "2026-01-02T10:00:00Z",
                        "end": "2026-01-02T10:20:00Z",
                        "type": "breast milk",
                        "method": "bottle",
                        "amount": 40,
                        "tags": ["Care"],
                    }
                ],
            }
        }
        with (
            tempfile.TemporaryDirectory() as directory,
            override_settings(MEDIA_ROOT=directory),
            patch("babybuddy.local_snapshot.check_destination"),
        ):
            counts = restore_snapshot(snapshot, directory, user)
            self.assertEqual(counts["feedings"], 1)
            feeding = Feeding.objects.get(pk=102)
            self.assertEqual(feeding.child_id, 101)
            self.assertEqual(feeding.duration.total_seconds(), 1200)
            self.assertEqual(list(feeding.tags.names()), ["Care"])
            self.assertEqual(
                Tag.objects.get(name="Care").last_used.isoformat(),
                "2026-01-02T10:20:00+00:00",
            )
            snapshot["resources"]["children"] = [
                {"id": 200, "first_name": "New", "birth_date": "2026-01-01"},
                {"id": 101, "first_name": "Duplicate", "birth_date": "2026-01-01"},
            ]
            with self.assertRaises(IntegrityError):
                restore_snapshot(snapshot, directory, user)
            self.assertFalse(Child.objects.filter(pk=200).exists())
            self.assertEqual(Child.objects.get(pk=101).first_name, "Baby")
