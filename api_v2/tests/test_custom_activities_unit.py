"""Transport validation and exception mapping without database access."""

from datetime import datetime, timezone
from unittest.mock import Mock, patch
from uuid import uuid4
from django.test import SimpleTestCase
from django.core.exceptions import PermissionDenied, ObjectDoesNotExist, ValidationError
from django.db import IntegrityError
from ninja.testing import TestClient
from pydantic import ValidationError as SchemaError
from api_v2 import custom_activities as api
from custom_activities.domain import InvalidActivity, ActivityConflict


class CustomActivityTransportTests(SimpleTestCase):
    def setUp(self):
        self.client = TestClient(api.router)
        self.user = Mock()
        self.classification = {
            "id": 1,
            "name": "Motor",
            "description": "",
            "icon": "",
            "archived": False,
            "version": 1,
        }
        self.definition = {
            "id": 1,
            "name": "Ball",
            "version": 1,
            "revision_id": 2,
            "category_id": 1,
            "category_name": "Move",
            "category_archived": False,
            "archived": False,
            "areas": [],
            "fields": [],
            "guidance": {},
        }
        self.entry = {
            "id": 1,
            "definition_id": 1,
            "revision_id": 2,
            "name": "Ball",
            "category_id": 1,
            "category_name": "Move",
            "child_id": 3,
            "child_name": "Test Child",
            "started_at": datetime(2026, 11, 30, tzinfo=timezone.utc),
            "ended_at": None,
            "duration_seconds": None,
            "notes": "",
            "answers": {},
            "fields": [],
            "areas": [],
            "version": 1,
        }

    def post(self, path, data):
        return self.client.post(
            path, json=data, user=self.user, _dont_enforce_csrf_checks=True
        )

    def test_catalog_and_classification_routes(self):
        with patch.object(
            api.services,
            "catalog",
            return_value={
                "permissions": {},
                "categories": [],
                "areas": [],
                "definitions": [],
            },
        ):
            self.assertEqual(
                self.client.get("/custom-activities/", user=self.user).status_code, 200
            )
        with patch.object(
            api.services, "save_classification", return_value=self.classification
        ) as save:
            for path in (
                "/custom-activities/catalog/areas/",
                "/custom-activities/catalog/categories/1/",
            ):
                self.assertEqual(self.post(path, {"name": "Motor"}).status_code, 200)
            self.assertEqual(save.call_args.args[-1], 1)

    def test_definition_routes_and_schema(self):
        with patch.object(
            api.services, "save_definition", return_value=self.definition
        ):
            for path in (
                "/custom-activities/definitions/",
                "/custom-activities/definitions/1/",
            ):
                self.assertEqual(
                    self.post(path, {"name": "Ball", "category_id": 1}).status_code, 200
                )
        for data in (
            {"name": "Ball", "category_id": 0},
            {"name": "Ball", "category_id": 1, "extra": True},
            {"name": "Ball", "category_id": 1, "guidance": {"suggested_minutes": 0}},
        ):
            with self.assertRaises(SchemaError):
                api.DefinitionInput(**data)

    def test_records_and_invalid_page(self):
        with patch.object(
            api.services,
            "records",
            return_value={
                "items": [self.entry],
                "total": 1,
                "page": 1,
                "page_size": 30,
                "server_now": self.entry["started_at"],
            },
        ):
            self.assertEqual(
                self.client.get("/custom-activities/entries/").status_code, 200
            )
            self.assertEqual(
                self.client.get("/custom-activities/entries/?page=0").status_code, 422
            )

    def test_start_and_finish(self):
        with patch.object(api.services, "start", return_value=self.entry):
            self.assertEqual(
                self.post(
                    "/custom-activities/start/",
                    {
                        "request_id": str(uuid4()),
                        "revision_id": 2,
                        "child_id": 3,
                        "started_at": "2026-11-30T12:00:00Z",
                    },
                ).status_code,
                200,
            )
        with patch.object(api.services, "finish", return_value=self.entry):
            self.assertEqual(
                self.post(
                    "/custom-activities/entries/1/finish/",
                    {"version": 1, "ended_at": "2026-11-30T13:00:00Z"},
                ).status_code,
                200,
            )

    def test_errors_are_explicit_and_localizable(self):
        for error, code in (
            (PermissionDenied(), 403),
            (ObjectDoesNotExist(), 404),
            (IntegrityError(), 409),
            (ActivityConflict(), 409),
            (InvalidActivity(), 422),
            (ValidationError("bad"), 422),
        ):
            with (
                self.subTest(error=error),
                patch.object(api.services, "catalog", side_effect=error),
            ):
                self.assertEqual(
                    self.client.get("/custom-activities/").status_code, code
                )

    def test_workspace_labels_follow_active_language(self):
        from django.utils.translation import override
        from dashboard.workspace.i18n import messages

        with override("pt-br"):
            labels = messages()
            self.assertEqual(labels["Custom activities"], "Atividades personalizadas")
            self.assertEqual(labels["Development areas"], "Áreas de desenvolvimento")
            self.assertEqual(labels["Start time"], "Hora de início")
        with override("en"):
            self.assertEqual(messages()["Custom activities"], "Custom activities")

    def test_weekly_routes(self):
        path = "/custom-activities/schedules/"
        data = dict(
            child_id=3,
            definition_id=5,
            version=0,
            at="08:00",
            zone="UTC",
            weekdays=[0, 4],
        )
        with patch.object(api.schedules, "save") as save:
            self.assertEqual(self.post(path, data).status_code, 200)
            save.assert_called_once()
            self.assertEqual(
                self.post(path, {**data, "weekdays": [7]}).status_code, 422
            )
            self.assertEqual(self.post(path, {**data, "at": "24:00"}).status_code, 422)
        with patch.object(api.schedules, "agenda", return_value=[]):
            self.assertEqual(
                self.client.get(path + "?child_id=3", user=self.user).json(), []
            )
        with patch.object(api.schedules, "handle", return_value=9):
            response = self.post(
                path + "decision/",
                dict(
                    child_id=3,
                    definition_id=5,
                    version=1,
                    planned_at="2026-12-21T08:00:00Z",
                    action="start",
                ),
            )
            self.assertEqual(response.json(), {"entry_id": 9})
