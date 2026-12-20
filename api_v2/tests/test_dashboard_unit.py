import json
from contextlib import ExitStack
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import ANY, Mock, patch

from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, SimpleTestCase, override_settings
from ninja.errors import HttpError

from api_v2 import dashboard
from core import models
from dashboard import read_model

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)


class ReadModelUnitTests(SimpleTestCase):
    def setUp(self):
        patcher = patch.object(read_model, "latest_activities", return_value=[])
        self.latest_activities = patcher.start()
        self.addCleanup(patcher.stop)

    @patch.object(read_model, "access_expired", return_value=False)
    def test_access_checks(self, expired):
        user = Mock(pk=1, is_active=True)
        user.has_perm.return_value = True
        read_model.require_access(user)
        user.has_perm.return_value = False
        with self.assertRaises(PermissionDenied):
            read_model.require_access(user)
        user.has_perm.return_value = True
        expired.return_value = True
        with self.assertRaises(PermissionDenied):
            read_model.require_access(user)
        user.is_active = False
        with self.assertRaises(PermissionDenied):
            read_model.require_access(user)

    @patch("core.food_display.food_details", return_value=[])
    @patch("taggit.managers._TaggableManager.names", return_value=["Tag"])
    def test_record_projection_uses_real_model_fields(self, tags, foods):
        rows = [
            (
                models.Feeding(
                    id=1,
                    child_id=1,
                    start=NOW,
                    duration=timedelta(minutes=20),
                    type="breast milk",
                    method="bottle",
                    amount=40,
                ),
                "feedings",
                "start",
                "feeding",
            ),
            (
                models.DiaperChange(
                    id=2, child_id=1, time=NOW, wet=True, solid=False, notes="Note"
                ),
                "changes",
                "time",
                "diaperchange",
            ),
            (
                models.Weight(id=3, child_id=1, date=date(2026, 11, 29), weight=3.1),
                "weight",
                "date",
                "weight",
            ),
            (
                models.Note(id=4, child_id=1, time=NOW, note="Journal"),
                "notes",
                "time",
                "note",
            ),
            (
                models.TummyTime(id=5, child_id=1, start=NOW),
                "tummy-times",
                "start",
                "tummytime",
            ),
        ]
        for row, kind, timestamp, route in rows:
            result = read_model.record_data(row, kind, timestamp, route)
            self.assertEqual(result["child_id"], 1)
            self.assertEqual(result["tags"], ["Tag"])
            self.assertTrue(result["at"].startswith("2026-11-29"))
        self.assertEqual(
            read_model.record_data(rows[0][0], *rows[0][1:])["duration_seconds"], 1200
        )
        self.assertEqual(
            read_model.record_data(rows[3][0], *rows[3][1:])["notes"], "Journal"
        )
        self.assertIsNone(
            read_model.record_data(rows[0][0], *rows[0][1:], can_change=False)[
                "edit_path"
            ]
        )

    def test_queries_only_permitted_models_and_handles_child_filter(self):
        user = Mock()
        user.has_perm.return_value = True
        children = [
            models.Child(
                id=1,
                first_name="Baby",
                last_name="Test",
                birth_date=date(2026, 1, 1),
                picture="children/1.jpg",
                slug="baby-test",
            ),
            models.Child(
                id=2, first_name="Other", birth_date=date(2026, 2, 1), slug="other"
            ),
        ]
        with ExitStack() as stack:
            breastfeeding_query = Mock()
            breastfeeding_query.order_by.return_value.first.return_value = None
            stack.enter_context(
                patch.object(
                    models.Feeding.objects, "filter", return_value=breastfeeding_query
                )
            )
            stack.enter_context(patch.object(read_model, "require_access"))
            stack.enter_context(
                patch.object(models.Child.objects, "order_by", return_value=children)
            )
            for kind, model, timestamp, route in read_model.SOURCES:
                query = Mock()
                query.count.return_value = 600
                query.filter.return_value = query
                query.order_by.return_value.prefetch_related.return_value = []
                stack.enter_context(
                    patch.object(model.objects, "all", return_value=query)
                )
            result = read_model.dashboard_data(user, 1)
            self.latest_activities.assert_called_once_with(user, ANY, 1)
            self.assertEqual(result["children"][0]["name"], "Baby Test")
            self.assertIsNone(result["children"][1]["picture"])
            self.assertTrue(result["truncated"])
            self.assertEqual(len(result["categories"]), len(read_model.SOURCES))
            with self.assertRaises(models.Child.DoesNotExist):
                read_model.dashboard_data(user, 999)
            user.has_perm.return_value = False
            self.assertEqual(read_model.dashboard_data(user)["categories"], [])

    def test_records_are_sorted_by_actual_instant(self):
        user = Mock()
        user.has_perm.return_value = True
        model = Mock()
        model._meta.model_name = "feeding"
        model._meta.verbose_name_plural = "Feedings"
        model.objects.all.return_value.count.return_value = 2
        model.objects.all.return_value.order_by.return_value.prefetch_related.return_value = [
            "first",
            "second",
        ]
        with (
            patch.object(
                read_model, "SOURCES", [("feedings", model, "start", "feeding")]
            ),
            patch.object(read_model, "require_access"),
            patch.object(models.Child.objects, "order_by", return_value=[]),
            patch.object(
                read_model,
                "record_data",
                side_effect=[
                    {"at": "2026-11-29T09:00:00-03:00"},
                    {"at": "2026-11-29T13:00:00+00:00"},
                ],
            ),
        ):
            result = read_model.dashboard_data(user)
            self.assertEqual(result["records"][0]["at"], "2026-11-29T13:00:00+00:00")
            self.assertFalse(result["truncated"])


class DashboardEndpointUnitTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().get("/")
        self.request.user = AnonymousUser()
        self.enterContext(
            patch("babybuddy.app_releases.latest_version", return_value="3.7.13")
        )

    def test_session_exposes_catalog_and_csrf_without_authentication(self):
        with override_settings(LOCAL_SANDBOX=True):
            result = dashboard.session(self.request)
        self.assertIsNone(result["username"])
        self.assertEqual(result["android_version"], "3.7.13")
        self.assertTrue(result["csrf_token"])
        self.assertTrue(result["sandbox"])
        self.assertIn("Overview", result["messages"])

    def test_login_accepts_valid_users_and_rejects_invalid_inactive_expired(self):
        user = Mock(pk=1, is_active=True)
        user.get_username.return_value = "local"
        payload = dashboard.LoginInput(username="local", password="test")
        with (
            patch.object(dashboard, "authenticate", return_value=user) as auth,
            patch.object(dashboard, "access_expired", return_value=False) as expired,
            patch.object(dashboard, "login") as login,
        ):
            login.side_effect = lambda request, current: setattr(
                request, "user", current
            )
            response = dashboard.sign_in.__wrapped__(self.request, payload)
            self.assertEqual(json.loads(response.content)["username"], "local")
            for invalid, is_expired in [
                (None, False),
                (Mock(is_active=False), False),
                (user, True),
            ]:
                auth.return_value = invalid
                expired.return_value = is_expired
                with self.assertRaises(HttpError):
                    dashboard.sign_in.__wrapped__(self.request, payload)

    def test_logout_returns_anonymous_session(self):
        with patch.object(dashboard, "logout") as logout:
            result = dashboard.sign_out(self.request)
        logout.assert_called_once_with(self.request)
        self.assertIsNone(result["username"])

    def test_overview_maps_access_and_missing_child_errors(self):
        with patch.object(
            dashboard, "dashboard_data", return_value={"total": 0}
        ) as service:
            self.assertEqual(dashboard.overview(self.request), {"total": 0})
            for exception, status in [
                (PermissionDenied, 403),
                (models.Child.DoesNotExist, 404),
            ]:
                service.side_effect = exception
                with self.assertRaises(HttpError) as caught:
                    dashboard.overview(self.request, 1)
                self.assertEqual(caught.exception.status_code, status)
