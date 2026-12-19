"""Bath and diaper contracts on a disposable SQLite database."""

import json
from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from core.models import Bath, Child, DiaperChange
from dashboard.workspace.resources import history


class BathCareIntegration(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "bath-test", password="test"
        )
        self.child = Child.objects.create(
            first_name="Synthetic", birth_date=date(2026, 1, 1)
        )
        self.client.force_login(self.user)

    def post(self, kind, values, suffix=""):
        return self.client.post(
            f"/api/v2/workspace/resources/{kind}/{suffix}",
            {"values": json.dumps(values)},
        )

    def test_bath_crud_summary_and_permissions(self):
        now = timezone.now() - timedelta(minutes=1)
        values = {"child": self.child.pk, "time": now.isoformat(), "notes": ""}
        response = self.post("baths", values)
        self.assertEqual(response.status_code, 200, response.content)
        pk = response.json()["id"]
        values.update(time=(now - timedelta(days=2)).isoformat(), notes="Earlier")
        self.assertEqual(self.post("baths", values).status_code, 200)
        summary = self.client.get(f"/api/v2/baths/summary/?child_id={self.child.pk}")
        self.assertEqual(summary.status_code, 200, summary.content)
        self.assertEqual(summary.json()["latest_at"], now.isoformat())
        rows = history(self.user, child_id=self.child.pk, kind="baths")["records"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["notes"], "Earlier")
        values.update(time=(now + timedelta(days=1)).isoformat())
        self.assertEqual(self.post("baths", values).status_code, 422)
        values.update(time=now.isoformat(), notes="Updated")
        self.assertEqual(self.post("baths", values, f"{pk}/").status_code, 200)
        self.assertEqual(Bath.objects.get(pk=pk).notes, "Updated")
        self.assertEqual(
            self.client.post(
                f"/api/v2/workspace/resources/baths/{pk}/delete/",
                data="{}",
                content_type="application/json",
            ).status_code,
            200,
        )
        self.client.logout()
        self.assertEqual(
            self.client.get(
                f"/api/v2/baths/summary/?child_id={self.child.pk}"
            ).status_code,
            401,
        )
        user = get_user_model().objects.create_user("blocked")
        self.client.force_login(user)
        self.assertEqual(self.post("baths", values).status_code, 403)
        self.assertEqual(
            self.client.get(
                f"/api/v2/baths/summary/?child_id={self.child.pk}"
            ).status_code,
            403,
        )

    def test_reusable_diaper_and_legacy_edit(self):
        values = {
            "child": self.child.pk,
            "time": (timezone.now() - timedelta(minutes=1)).isoformat(),
            "wet": True,
            "solid": False,
            "reusable": True,
        }
        response = self.post("changes", values)
        self.assertEqual(response.status_code, 200, response.content)
        pk = response.json()["id"]
        self.assertTrue(DiaperChange.objects.get(pk=pk).reusable)
        del values["reusable"]
        self.assertEqual(self.post("changes", values, f"{pk}/").status_code, 200)
        self.assertTrue(DiaperChange.objects.get(pk=pk).reusable)
        values["reusable"] = "invalid"
        self.assertEqual(self.post("changes", values).status_code, 422)

    def test_diaper_new_and_legacy_payloads(self):
        values = {
            "child": self.child.pk,
            "time": (timezone.now() - timedelta(minutes=1)).isoformat(),
            "wet": True,
            "solid": False,
        }
        for value in [True, False, None]:
            if value is not None:
                values["rash_cream"] = value
            else:
                values.pop("rash_cream", None)
            response = self.post("changes", values)
            self.assertEqual(response.status_code, 200, response.content)
            pk = response.json()["id"]
            self.assertIs(DiaperChange.objects.get(pk=pk).rash_cream, value)
            values.pop("rash_cream", None)
            self.assertEqual(self.post("changes", values, f"{pk}/").status_code, 200)
            self.assertIs(DiaperChange.objects.get(pk=pk).rash_cream, value)
        values["rash_cream"] = "invalid"
        self.assertEqual(self.post("changes", values).status_code, 422)
