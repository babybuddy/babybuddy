"""Permission boundaries and latest activity projection."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch
from django.test import SimpleTestCase
from django.core.exceptions import PermissionDenied
from ninja.errors import HttpError
from core.models import Child
from dashboard.latest_activity_cards import latest_cards
from api_v2.latest_activity_cards import latest


class LatestActivityCardsTests(SimpleTestCase):
    @patch("dashboard.latest_activity_cards.record_data")
    @patch("dashboard.latest_activity_cards.timezone.now")
    @patch("dashboard.latest_activity_cards.Child.objects.get")
    @patch("dashboard.latest_activity_cards.require_access")
    def test_latest_records_use_end_time_and_respect_permissions(
        self, access, child, now, project
    ):
        now.return_value = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
        end = now.return_value - timedelta(minutes=5)
        model = Mock()
        model._meta.model_name = "feeding"
        row = SimpleNamespace(method="left breast", end=end)
        query = (
            model.objects.filter.return_value.order_by.return_value.prefetch_related.return_value
        )
        query.first.return_value = row
        project.side_effect = lambda *a, **kw: {"at": "start"}
        user = Mock()
        user.has_perm.return_value = True
        with patch(
            "dashboard.latest_activity_cards.SOURCES",
            [
                ("feedings", model, "start", "feeding"),
                ("weight", model, "date", "weight"),
            ],
        ):
            result = latest_cards(user, 4)
            self.assertEqual(
                result,
                [
                    {
                        "at": "start",
                        "elapsed_at": end.isoformat(),
                        "is_breastfeeding": True,
                    }
                ],
            )
            model.objects.filter.assert_called_once_with(
                child=child.return_value, start__lte=now.return_value
            )
            row.end = None
            row.method = "bottle"
            self.assertEqual(latest_cards(user, 4)[0]["elapsed_at"], "start")
            row.end = now.return_value + timedelta(hours=1)
            self.assertFalse(latest_cards(user, 4)[0]["is_breastfeeding"])
            query.first.return_value = None
            self.assertEqual(latest_cards(user, 4), [])
            user.has_perm.return_value = False
            self.assertEqual(latest_cards(user, 4), [])
        access.assert_called_with(user)

    @patch("api_v2.latest_activity_cards.latest_cards")
    def test_endpoint_maps_authorization_and_missing_child(self, cards):
        request = SimpleNamespace(user=Mock())
        cards.return_value = []
        self.assertEqual(latest(request, 1), [])
        for exception, status in [
            (PermissionDenied(), 403),
            (Child.DoesNotExist(), 404),
        ]:
            cards.side_effect = exception
            with self.assertRaises(HttpError) as error:
                latest(request, 1)
            self.assertEqual(error.exception.status_code, status)
