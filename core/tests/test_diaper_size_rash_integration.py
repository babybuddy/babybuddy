"""CRUD, inventory and replay against a disposable database."""

import json
import uuid
from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from core.models import Child, DiaperChange, Weight
from core.diaper_inventory_services import configure, adjust
from dashboard.workspace.resources import history


class DiaperSizeRashIntegration(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "rash-test", password="test"
        )
        self.child = Child.objects.create(
            first_name="Synthetic", birth_date=date(2026, 1, 1)
        )
        self.client.force_login(self.user)
        self.values = {
            "child": self.child.pk,
            "time": (timezone.now() - timedelta(minutes=1)).isoformat(),
            "wet": True,
            "solid": False,
        }

    def post(self, values, suffix="", **headers):
        return self.client.post(
            f"/api/v2/workspace/resources/changes/{suffix}",
            {"values": json.dumps(values)},
            **headers,
        )

    def test_optional_crud_legacy_preservation_and_history(self):
        for severity in ["", "mild", "moderate", "severe"]:
            values = self.values | {"rash_severity": severity}
            response = self.post(values)
            self.assertEqual(response.status_code, 200, response.content)
            pk = response.json()["id"]
            self.assertEqual(DiaperChange.objects.get(pk=pk).rash_severity, severity)
            self.assertEqual(self.post(self.values, f"{pk}/").status_code, 200)
            self.assertEqual(DiaperChange.objects.get(pk=pk).rash_severity, severity)
            if severity:
                rows = history(self.user, child_id=self.child.pk, kind="changes")[
                    "records"
                ]
                self.assertTrue(
                    any(
                        d["value"] == severity.title()
                        for r in rows
                        for d in r["details"]
                    )
                )
            self.assertEqual(
                self.post(self.values | {"rash_severity": ""}, f"{pk}/").status_code,
                200,
            )
            self.assertEqual(DiaperChange.objects.get(pk=pk).rash_severity, "")
        self.assertEqual(
            self.post(self.values | {"rash_severity": "invalid"}).status_code, 422
        )
        form = self.client.get(
            f"/api/v2/workspace/forms/changes/?child_id={self.child.pk}"
        ).json()
        field = next(f for f in form["fields"] if f["name"] == "rash_severity")
        self.assertEqual(field["type"], "radio")
        self.assertFalse(field["required"])
        with self.assertRaises(IntegrityError), transaction.atomic():
            DiaperChange.objects.create(
                child=self.child, wet=True, solid=False, rash_severity="invalid"
            )

    def test_inventory_projection_permission_and_offline_replay(self):
        configure(self.user, self.child.pk, "size_03", 3)
        adjust(self.user, self.child.pk, "size_03", 30, "add")
        today = timezone.localdate()
        Weight.objects.create(
            child=self.child, date=today - timedelta(days=8), weight=3200, unit="g"
        )
        Weight.objects.create(
            child=self.child, date=today - timedelta(days=2), weight=3.45, unit="kg"
        )
        path = f"/api/v2/children/{self.child.pk}/diaper-inventory/"
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(data["size_forecast"]["status"], "estimated")
        self.assertEqual(data["size_forecast"]["days_until_change"], 84)
        self.assertEqual(
            data["size_forecast"]["change_on"], (today + timedelta(days=84)).isoformat()
        )
        self.assertIsNone(data["size_forecast"]["horizon_days"])
        self.assertEqual(data["size_forecast"]["reference"]["min_kg"], 4.25)
        key = str(uuid.uuid4())
        values = self.values | {
            "rash_severity": "severe",
            "time": timezone.now().isoformat(),
        }
        a = self.post(values, HTTP_X_OPERATION_KEY=key)
        b = self.post(values, HTTP_X_OPERATION_KEY=key)
        self.assertEqual(a.status_code, 200, a.content)
        self.assertEqual(a.json(), b.json())
        self.assertEqual(DiaperChange.objects.count(), 1)
        self.assertEqual(self.client.get(path).json()["balance"], 29)
        viewer = get_user_model().objects.create_user("stock-viewer")
        viewer.user_permissions.add(
            *Permission.objects.filter(codename__in=["view_child", "view_diaperchange"])
        )
        self.client.force_login(viewer)
        data = self.client.get(path).json()
        self.assertEqual(data["size_forecast"]["status"], "permission_denied")
        self.assertIsNone(data["size_forecast"]["latest_weight_kg"])
        self.assertEqual(self.post(values).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(path).status_code, 401)
