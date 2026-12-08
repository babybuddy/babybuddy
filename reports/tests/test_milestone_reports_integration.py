"""Real history permissions, child isolation and period boundaries."""

from datetime import date
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from core.models import Child, MilestoneAchievement, DevelopmentalMilestone
from reports.pdf.queries import snapshot


class MilestoneReportIntegration(TestCase):
    def test_history_keeps_old_achievements_and_filters_custom_permissions(self):
        user = get_user_model().objects.create_user("history", password="test")
        user.user_permissions.add(
            *Permission.objects.filter(
                codename__in=[
                    "view_child",
                    "view_milestoneachievement",
                    "view_developmentalmilestone",
                ]
            )
        )
        child = Child.objects.create(first_name="History", birth_date=date(2026, 1, 1))
        other = Child.objects.create(first_name="Other", birth_date=date(2026, 1, 1))
        definition = DevelopmentalMilestone.objects.create(
            name="Puzzle", minimum_months=1, maximum_months=2, source_name="Family"
        )
        code = f"custom_{definition.pk}"
        MilestoneAchievement.objects.create(
            child=child, code=code, achieved_on=date(2026, 2, 2)
        )
        MilestoneAchievement.objects.create(
            child=other, code=code, achieved_on=date(2026, 2, 3)
        )
        self.client.force_login(user)
        result = self.client.get(
            "/api/v2/reports/milestones-achieved/", {"child_id": child.pk}
        )
        self.assertEqual(result.status_code, 200, result.content)
        self.assertEqual(result.json()["data"][0]["x"], ["2026-02-02"])
        self.assertIn("Family", result.json()["data"][0]["text"][0])
        self.assertEqual(result.json()["milestones"][0]["text"], "Puzzle")
        data, permissions = snapshot(user, child, 7, date(2026, 2, 2), "UTC")
        self.assertEqual(len(data["records"]), 1)
        self.assertIn("core.view_developmentalmilestone", permissions)
        data, _ = snapshot(user, child, 7, date(2026, 2, 9), "UTC")
        self.assertEqual(data["records"], [])
        user.user_permissions.remove(
            Permission.objects.get(codename="view_developmentalmilestone")
        )
        result = self.client.get(
            "/api/v2/reports/milestones-achieved/", {"child_id": child.pk}
        )
        self.assertEqual(result.json()["data"], [])
        user.user_permissions.remove(
            Permission.objects.get(codename="view_milestoneachievement")
        )
        result = self.client.get(
            "/api/v2/reports/milestones-achieved/", {"child_id": child.pk}
        )
        self.assertEqual(result.status_code, 403)
