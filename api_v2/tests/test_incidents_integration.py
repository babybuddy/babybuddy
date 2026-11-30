"""Incident CRUD and migration integration against an isolated test database."""

import json
from datetime import date
from importlib import import_module
from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import connection
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from core.models import Child, Incident, IncidentType
from dashboard.workspace import resources


class IncidentIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "incident-test", password="test"
        )
        self.child = Child.objects.create(
            first_name="Test", birth_date=date(2026, 1, 1)
        )
        self.situation = IncidentType.objects.get(name="Fever")
        self.client.force_login(self.user)

    def test_catalog_seed_repeat_preserves_records(self):
        self.assertEqual(IncidentType.objects.count(), 5)
        self.situation.name = "Changed by family"
        self.situation.save()
        self.assertEqual(
            IncidentType.objects.get(pk=self.situation.pk).name, "Changed by family"
        )
        # The migration executes once on upgrade; repeated forward execution is
        # tested on its original catalog without changing user-authored labels.
        self.situation.name = "Fever"
        self.situation.save()
        seed = import_module("core.migrations.0049_incident_tracking").seed_situations
        seed(apps, SimpleNamespace(connection=connection))
        self.assertEqual(IncidentType.objects.count(), 5)

    def test_api_create_edit_history_and_protection(self):
        response = self.client.post(
            "/api/v2/workspace/resources/incident-types/",
            {"values": json.dumps({"name": "Rash"})},
        )
        self.assertEqual(response.status_code, 200, response.content)
        situation_id = response.json()["id"]
        values = {
            "child": self.child.pk,
            "situation": situation_id,
            "time": timezone.now().isoformat(),
            "notes": "Observed",
            "intensity": "moderate",
        }
        response = self.client.post(
            "/api/v2/workspace/resources/incidents/", {"values": json.dumps(values)}
        )
        self.assertEqual(response.status_code, 200, response.content)
        pk = response.json()["id"]
        record = Incident.objects.get(pk=pk)
        self.assertEqual(record.child_id, self.child.pk)
        self.assertEqual(record.intensity, "moderate")
        with self.assertRaises(ProtectedError):
            record.situation.delete()
        history = resources.history(self.user, child_id=self.child.pk, kind="incidents")
        self.assertEqual(history["count"], 1)
        self.assertEqual(history["records"][0]["notes"], "Observed")
        values["notes"] = "Corrected"
        response = self.client.post(
            f"/api/v2/workspace/resources/incidents/{pk}/",
            {"values": json.dumps(values)},
        )
        self.assertEqual(response.status_code, 200, response.content)
        blocked = self.client.post(
            f"/api/v2/workspace/resources/incident-types/{situation_id}/delete/",
            data="{}",
            content_type="application/json",
        )
        self.assertEqual(blocked.status_code, 422)
        self.assertIn("situation", blocked.content.decode())
        self.client.post(
            f"/api/v2/workspace/resources/incidents/{pk}/delete/",
            data="{}",
            content_type="application/json",
        )
        self.assertFalse(Incident.objects.filter(pk=pk).exists())

    def test_invalid_and_unauthorized_requests(self):
        response = self.client.post(
            "/api/v2/workspace/resources/incidents/",
            {"values": json.dumps({"child": self.child.pk})},
        )
        self.assertEqual(response.status_code, 422)
        self.assertFalse(Incident.objects.exists())
        user = get_user_model().objects.create_user("restricted")
        self.client.force_login(user)
        self.assertEqual(
            self.client.get("/api/v2/workspace/forms/incidents/").status_code, 403
        )
        self.client.logout()
        self.assertEqual(
            self.client.get("/api/v2/workspace/forms/incidents/").status_code, 401
        )
