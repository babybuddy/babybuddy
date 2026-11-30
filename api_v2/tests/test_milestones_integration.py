"""Database uniqueness, child isolation, routing, session, and CSRF contracts."""

from datetime import date
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction
from django.test import TestCase, Client
from core.models import Child, MilestoneAchievement


class MilestoneIntegration(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "milestone-test", password="test"
        )
        self.child = Child.objects.create(
            first_name="Synthetic", birth_date=date(2026, 1, 1)
        )
        self.other = Child.objects.create(
            first_name="Other", birth_date=date(2026, 2, 1)
        )
        self.client.force_login(self.user)
        self.url = "/api/v2/milestones/"
        self.payload = {
            "child_id": self.child.pk,
            "code": "br_watches_face",
            "day": "2026-02-01",
            "achieved": True,
        }

    def post(self, **changes):
        return self.client.post(
            self.url + "observation/",
            {**self.payload, **changes},
            content_type="application/json",
        )

    def test_roundtrip_history_idempotency_and_child_isolation(self):
        with patch(
            "core.milestones.services.timezone.localdate", return_value=date(2026, 6, 1)
        ):
            self.assertEqual(self.post().status_code, 200)
            self.assertEqual(self.post().status_code, 200)
            self.assertEqual(MilestoneAchievement.objects.count(), 1)
            page = self.client.get(
                self.url, {"child_id": self.child.pk, "day": "2026-01-31"}
            )
            self.assertEqual(page.status_code, 200, page.content)
            row = next(
                r for r in page.json()["items"] if r["code"] == "br_watches_face"
            )
            self.assertEqual(row["status"], "expected")
            page = self.client.get(
                self.url, {"child_id": self.other.pk, "day": "2026-03-01"}
            ).json()
            self.assertTrue(all(r["achieved_on"] is None for r in page["items"]))
            with self.assertRaises(IntegrityError), transaction.atomic():
                MilestoneAchievement.objects.create(
                    child=self.child,
                    code="br_watches_face",
                    achieved_on=date(2026, 2, 1),
                )
            self.assertEqual(self.post(achieved=False).status_code, 200)
            self.assertEqual(self.post(achieved=False).status_code, 200)
            self.assertFalse(MilestoneAchievement.objects.exists())
            for changes in [
                {"day": "2026-07-01"},
                {"day": "2025-12-31"},
                {"code": "unknown"},
                {"extra": "forbidden"},
                {"day": "bad"},
            ]:
                self.assertEqual(self.post(**changes).status_code, 422)

    def test_permissions_session_csrf_and_invalid_child(self):
        self.assertTrue(self.client.get("/api/v2/workspace/").json()["can_milestones"])
        self.assertEqual(
            self.client.get(
                self.url, {"child_id": 999999, "day": "2026-02-01"}
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                self.url, {"child_id": self.child.pk, "day": "bad"}
            ).status_code,
            422,
        )
        secure = Client(enforce_csrf_checks=True)
        secure.force_login(self.user)
        self.assertEqual(
            secure.post(
                self.url + "observation/", self.payload, content_type="application/json"
            ).status_code,
            403,
        )
        reader = get_user_model().objects.create_user("milestone-reader")
        self.client.force_login(reader)
        self.assertEqual(
            self.client.get(
                self.url, {"child_id": self.child.pk, "day": "2026-02-01"}
            ).status_code,
            403,
        )
        reader.user_permissions.add(
            *Permission.objects.filter(
                content_type__app_label="core",
                codename__in=["view_child", "view_milestoneachievement"],
            )
        )
        page = self.client.get(
            self.url, {"child_id": self.child.pk, "day": "2026-02-01"}
        )
        self.assertEqual(page.status_code, 200)
        self.assertFalse(page.json()["can_mark"])
        self.assertFalse(page.json()["can_clear"])
        self.assertEqual(self.post().status_code, 403)
        self.client.logout()
        self.assertEqual(
            self.client.get(
                self.url, {"child_id": self.child.pk, "day": "2026-02-01"}
            ).status_code,
            401,
        )
