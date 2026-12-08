"""Custom definition creation and per-child realization through the real API."""

from datetime import date
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, Client
from core.models import Child, DevelopmentalMilestone, MilestoneAchievement


class CustomMilestoneIntegration(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "custom-milestone-test", password="test"
        )
        self.child = Child.objects.create(
            first_name="Synthetic", birth_date=date(2026, 1, 1)
        )
        self.other = Child.objects.create(
            first_name="Other", birth_date=date(2026, 1, 1)
        )
        self.client.force_login(self.user)
        self.values = dict(
            name="First puzzle",
            description="Places a piece.",
            minimum_months="1",
            maximum_months="2",
            source_name="",
            source_url="",
        )
        self.url = "/api/v2/milestones/definitions/"

    def test_create_project_achieve_and_age_constraint(self):
        self.assertEqual(self.client.get(self.url + "form/").status_code, 200)
        self.assertTrue(
            self.client.get("/api/v2/workspace/").json()["can_create_milestones"]
        )
        result = self.client.post(
            self.url, self.values, content_type="application/json"
        )
        self.assertEqual(result.status_code, 200, result.content)
        code = result.json()["code"]
        for child in [self.child, self.other]:
            page = self.client.get(
                "/api/v2/milestones/", {"child_id": child.pk, "day": "2026-04-01"}
            ).json()
            item = next(row for row in page["items"] if row["code"] == code)
            self.assertEqual(item["status"], "overdue")
            self.assertEqual(item["description"], "Places a piece.")
            self.assertEqual(item["source_url"], "")
        with patch(
            "core.milestones.services.timezone.localdate", return_value=date(2026, 4, 1)
        ):
            result = self.client.post(
                "/api/v2/milestones/observation/",
                dict(
                    child_id=self.child.pk, code=code, day="2026-02-15", achieved=True
                ),
                content_type="application/json",
            )
            self.assertEqual(result.status_code, 200, result.content)
        self.assertEqual(MilestoneAchievement.objects.get().child_id, self.child.pk)
        with self.assertRaises(IntegrityError), transaction.atomic():
            DevelopmentalMilestone.objects.create(
                name="Invalid", minimum_months=5, maximum_months=4
            )
        result = self.client.post(
            self.url,
            {**self.values, "maximum_months": "0"},
            content_type="application/json",
        )
        self.assertEqual(result.status_code, 422)
        self.assertIn("maximum_months", result.json()["errors"])
        self.assertEqual(DevelopmentalMilestone.objects.count(), 1)

    def test_permissions_csrf_and_authentication(self):
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(
            csrf.post(
                self.url, self.values, content_type="application/json"
            ).status_code,
            403,
        )
        blocked = get_user_model().objects.create_user("custom-blocked")
        self.client.force_login(blocked)
        self.assertEqual(self.client.get(self.url + "form/").status_code, 403)
        self.assertEqual(
            self.client.post(
                self.url, self.values, content_type="application/json"
            ).status_code,
            403,
        )
        self.client.logout()
        self.assertEqual(self.client.get(self.url + "form/").status_code, 401)

    def test_seen_before_is_atomic_and_applies_only_to_selected_child(self):
        values = {
            **self.values,
            "seen_before": True,
            "child_id": self.child.pk,
            "achieved_on": "2026-02-01",
        }
        with patch(
            "core.milestones.services.timezone.localdate", return_value=date(2026, 4, 1)
        ):
            result = self.client.post(self.url, values, content_type="application/json")
            self.assertEqual(result.status_code, 200, result.content)
            code = result.json()["code"]
            self.assertEqual(
                MilestoneAchievement.objects.get(code=code).achieved_on,
                date(2026, 2, 1),
            )
            self.assertFalse(
                MilestoneAchievement.objects.filter(child=self.other).exists()
            )
            invalid = self.client.post(
                self.url,
                {**values, "achieved_on": None},
                content_type="application/json",
            )
            self.assertEqual(invalid.status_code, 422)
            self.assertEqual(DevelopmentalMilestone.objects.count(), 1)
            with patch(
                "core.milestones.custom.MilestoneAchievement.objects.create",
                side_effect=RuntimeError("storage"),
            ):
                with self.assertRaises(RuntimeError):
                    self.client.post(self.url, values, content_type="application/json")
            self.assertEqual(DevelopmentalMilestone.objects.count(), 1)
