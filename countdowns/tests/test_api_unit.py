from types import SimpleNamespace as NS
from datetime import datetime, timezone
from unittest.mock import Mock, patch
from uuid import uuid4
from django.test import SimpleTestCase, override_settings
from ninja.errors import HttpError
from api_v2 import countdowns as api


class CountdownApiUnitTests(SimpleTestCase):
    def setUp(self):
        self.request = Mock()
        self.request.method = "GET"
        self.request.META = {}
        self.request.COOKIES = {}
        self.request._dont_enforce_csrf_checks = True

    @patch("api_v2.countdowns.queries")
    @patch("api_v2.countdowns.services")
    @patch("api_v2.countdowns.CountdownActivity")
    def test_endpoints_delegate_typed_values(self, model, service, queries):
        api.countdowns(self.request)
        preset = api.PresetInput(reason="Burping", minutes=20)
        api.create_preset(self.request, preset)
        api.edit_preset(self.request, 1, preset)
        api.start(
            self.request, api.StartInput(preset_id=1, child_id=1, request_id=uuid4())
        )
        api.detail(self.request, 1)
        api.cancel(self.request, 1)
        api.notes(self.request, 1, api.NotesInput(notes="Done", version=2))
        service.save_notes.assert_called_once_with(
            self.request.user, 1, notes="Done", version=2
        )
        for kwargs in [
            {"page": 0},
            {"page": 100001},
            {"since": datetime(2026, 1, 1)},
            {
                "since": datetime(2026, 2, 1, tzinfo=timezone.utc),
                "until": datetime(2026, 1, 1, tzinfo=timezone.utc),
            },
        ]:
            with self.assertRaises(HttpError):
                api.countdowns(self.request, **kwargs)

    def test_conflict_maps_to_409(self):
        @api.conflicts
        def fail():
            raise api.services.Conflict("changed")

        with self.assertRaises(HttpError) as error:
            fail()
        self.assertEqual(error.exception.status_code, 409)

    @override_settings(WEB_PUSH_PUBLIC_KEY="public")
    @patch("api_v2.countdowns.push")
    @patch("api_v2.countdowns.PushSubscription")
    @patch("api_v2.countdowns.require_active")
    def test_push_devices_own_account(self, active, model, push):
        model.objects.filter.return_value.values.return_value = []
        self.assertEqual(api.devices(self.request)["public_key"], "public")
        push.subscribe.return_value = NS(pk=1, active=True)
        self.assertEqual(
            api.subscribe(
                self.request,
                api.SubscriptionInput(
                    endpoint="https://example.com",
                    keys=api.PushKeys(p256dh="x", auth="y"),
                ),
            )["id"],
            1,
        )
        model.objects.get.return_value = Mock(pk=1)
        self.assertFalse(api.unsubscribe(self.request, 1)["active"])
        model.objects.get.assert_called_once_with(pk=1, user=self.request.user)
