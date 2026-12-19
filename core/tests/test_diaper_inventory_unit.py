from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo
from django.test import SimpleTestCase
from django.core.exceptions import PermissionDenied, ValidationError
from core.diaper_inventory import forecast, SIZE_IDS
from core import (
    diaper_inventory_services as services,
    diaper_inventory_tracking as tracking,
)
from api_v2 import diaper_inventory as api
from notifications import diaper_alerts as alerts

NOW = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)


class ForecastTests(SimpleTestCase):
    def test_seven_day_rate_and_stock(self):
        times = [NOW - timedelta(days=10)] + [
            NOW - timedelta(hours=h) for h in range(1, 169, 3)
        ]
        for balance, status in [(24, "low"), (47, "ok"), (0, "empty"), (-4, "empty")]:
            result = forecast(times, balance, NOW, timezone.utc, 3)
            self.assertEqual(result["status"], status)
            self.assertEqual(result["daily_average"], 8)
            self.assertEqual(result["days_remaining"], max(0, balance) / 8)
        self.assertEqual(
            forecast(times, 24, NOW, timezone.utc, 3)["estimated_end"],
            (NOW + timedelta(days=3)).isoformat(),
        )

    def test_first_change_starts_estimate(self):
        result = forecast([NOW], 47, NOW, timezone.utc, 3)
        self.assertEqual(result["daily_average"], 1)
        self.assertEqual(result["days_remaining"], 47)
        self.assertTrue(result["sufficient_data"])

    def test_no_recent_data_and_future_records(self):
        for times in [[], [NOW + timedelta(seconds=1)], [NOW - timedelta(days=8)]]:
            result = forecast(times, 47, NOW, timezone.utc, 3)
            self.assertIsNone(result["days_remaining"])
            self.assertIsNone(result["estimated_end"])
            self.assertEqual(result["status"], "insufficient")

    def test_partial_history_and_exact_window_boundaries(self):
        for hours, daily in [
            (0, 2),
            (24, 2),
            (36, 2 / 1.5),
            (48, 1),
            (72, 2 / 3),
            (168, 2 / 7),
            (192, 1 / 7),
        ]:
            result = forecast(
                [NOW - timedelta(hours=hours), NOW],
                47,
                NOW,
                ZoneInfo("America/New_York"),
                3,
            )
            self.assertEqual(result["daily_average"], daily)
        times = [
            NOW - timedelta(days=10),
            NOW - timedelta(days=7),
            NOW - timedelta(days=7, seconds=1),
            NOW + timedelta(seconds=1),
        ]
        result = forecast(times, 47, NOW, timezone.utc, 3)
        self.assertEqual(result["sample_records"], 1)
        self.assertEqual(result["daily_average"], 1 / 7)
        self.assertEqual(len(SIZE_IDS), 7)


class ServiceTests(SimpleTestCase):
    def setUp(self):
        self.user = Mock(is_active=True)
        self.user.has_perm.return_value = True
        self.patches = [
            patch.object(services, name)
            for name in [
                "require_active",
                "Child",
                "DiaperProfile",
                "DiaperSizeHistory",
                "DiaperStock",
                "DiaperChange",
            ]
        ]
        self.mocks = [item.start() for item in self.patches]
        for item in self.patches:
            self.addCleanup(item.stop)
        (
            self.active,
            self.child,
            self.profile,
            self.history,
            self.stock,
            self.changes,
        ) = self.mocks
        self.profile.objects.get_or_create.return_value = (
            NS(current_size="size_03", activated_at=NOW, save=Mock()),
            False,
        )
        self.stock.objects.get_or_create.return_value = (NS(pk=2, balance=5), False)

    def test_authorization_and_size_validation(self):
        services.authorize(self.user)
        self.user.has_perm.return_value = False
        with self.assertRaises(PermissionDenied):
            services.authorize(self.user, "core.change_child")
        with self.assertRaises(ValidationError):
            services.validate_size("P")

    def test_configuration_and_history(self):
        with patch.object(services.timezone, "now", return_value=NOW):
            services.configure.__wrapped__(self.user, 1, "size_03", 3)
            self.history.objects.create.assert_not_called()
            services.configure.__wrapped__(self.user, 1, "size_04", 0)
            self.history.objects.create.assert_called_once()
            obj = self.profile.objects.get_or_create.return_value[0]
            self.profile.objects.get_or_create.return_value = (obj, True)
            services.configure.__wrapped__(self.user, 1, "size_03", 365)
        for value in [-1, 366, True, 1.5]:
            with self.assertRaises(ValidationError):
                services.configure.__wrapped__(self.user, 1, "size_03", value)

    @patch.object(services, "move")
    def test_adjust_operations_and_validation(self, move):
        services.adjust.__wrapped__(self.user, 1, "size_03", 12, "add")
        self.assertEqual(move.call_args.args[1], 12)
        services.adjust.__wrapped__(self.user, 1, "size_03", 0, "set", "Counted")
        self.assertEqual(move.call_args.args[1], -5)
        for quantity, operation, note in [
            (-1, "add", ""),
            (1000001, "add", ""),
            (True, "add", ""),
            (0, "add", ""),
            (1, "set", " "),
            (1, "bad", ""),
        ]:
            with self.assertRaises(ValidationError):
                services.adjust.__wrapped__(
                    self.user, 1, "size_03", quantity, operation, note
                )

    def test_projection_profiles_and_history(self):
        self.profile.objects.filter.return_value.first.return_value = NS(
            current_size="size_03", alert_days=3
        )
        self.stock.objects.filter.return_value.values_list.return_value = [
            ("size_03", 24),
            ("size_04", 80),
        ]
        self.history.objects.filter.return_value = [NS(size="size_03", changed_at=NOW)]
        entries = self.changes.objects.filter.return_value
        entries.order_by.return_value.values_list.return_value.first.return_value = (
            NOW - timedelta(days=20)
        )
        entries.filter.return_value.values_list.return_value = [
            NOW - timedelta(days=1)
        ] * 14
        with patch.object(services.timezone, "now", return_value=NOW):
            result = services.projection(1)
            self.assertEqual(result["available"], 24)
            self.assertEqual(result["history"][0]["size"], "size_03")
            self.profile.objects.filter.return_value.first.return_value = None
            entries.order_by.return_value.values_list.return_value.first.return_value = (
                None
            )
            self.assertEqual(services.projection(1)["status"], "unconfigured")

    @patch("core.diaper_size_services.size_forecast", return_value=None)
    @patch.object(alerts, "message", return_value="Low")
    @patch.object(alerts, "refresh")
    def test_summary_uses_latched_alert(self, refresh, message, size_forecast):
        refresh.return_value = (
            NS(status="low"),
            {"status": "ok", "current_size": None},
        )
        self.assertEqual(services.summary(self.user, 1)["status"], "low")
        refresh.return_value = (NS(status="ok"), {"status": "ok", "current_size": None})
        self.assertEqual(services.summary(self.user, 1)["alert_message"], "")


class TrackingTests(SimpleTestCase):
    @patch("core.diaper_inventory_models.DiaperStockMovement")
    @patch("core.diaper_inventory_models.DiaperStock")
    def test_move_and_deletion(self, stock, movement):
        tracking.move(2, -1, "change", "default", 3)
        self.assertEqual(
            movement.objects.using.return_value.create.call_args.kwargs["delta"], -1
        )
        instance = NS(inventory_stock_id=2, pk=3, child_id=1)
        sender = Mock()
        sender.objects.using.return_value.filter.return_value.values_list.return_value.first.return_value = (
            2
        )
        from core.models import Child

        with patch.object(Child, "objects") as children:
            children.using.return_value.select_for_update.return_value.filter.return_value = (
                []
            )
            tracking.restore_deleted(sender, instance, "default")
            self.assertEqual(
                movement.objects.using.return_value.create.call_args.kwargs["delta"], 1
            )
            stock.objects.using.return_value.filter.return_value.exists.return_value = (
                False
            )
            tracking.restore_deleted(sender, instance, "default")
            sender.objects.using.return_value.filter.return_value.values_list.return_value.first.return_value = (
                None
            )
            tracking.restore_deleted(sender, instance, "default")
            tracking.restore_deleted(sender, instance, "default", origin=Child())
            tracking.restore_deleted(
                sender, instance, "default", origin=NS(model=Child)
            )

    @patch("core.diaper_inventory_models.DiaperStock")
    @patch("core.diaper_inventory_models.DiaperSizeHistory")
    @patch("core.diaper_inventory_models.DiaperProfile")
    def test_select_stock_by_historical_size(self, profile, history, stock):
        query = profile.objects.using.return_value.filter.return_value
        query.first.return_value = None
        item = NS(child_id=1, time=NOW)
        self.assertIsNone(tracking.stock_for_change(item, "default"))
        query.first.return_value = NS(
            activated_at=NOW + timedelta(days=1), current_size="size_03"
        )
        self.assertIsNone(tracking.stock_for_change(item, "default"))
        query.first.return_value.activated_at = NOW
        stock.objects.using.return_value.get_or_create.return_value = (NS(pk=2), True)
        history.objects.using.return_value.filter.return_value.first.return_value = None
        self.assertEqual(tracking.stock_for_change(item, "default"), 2)
        history.objects.using.return_value.filter.return_value.first.return_value = NS(
            size="size_02"
        )
        tracking.stock_for_change(item, "default")
        self.assertEqual(
            stock.objects.using.return_value.get_or_create.call_args.kwargs["size"],
            "size_02",
        )

    @patch("core.models.Child")
    @patch.object(tracking, "move")
    @patch.object(tracking, "stock_for_change", return_value=2)
    @patch.object(
        tracking.transaction, "atomic", side_effect=lambda **kw: nullcontext()
    )
    @patch.object(tracking.router, "db_for_write", return_value="default")
    def test_save_create_edit_reassign_and_noop(
        self, router, atomic, select, move, child
    ):
        class Base:
            def save(self, *args, **kwargs):
                self.pk = 9

        class Entry(tracking.DiaperInventoryTracking, Base):
            objects = Mock()
            pk = None
            child_id = 1
            reusable = False

        child.objects.using.return_value.select_for_update.return_value.filter.return_value.order_by.return_value = (
            []
        )
        entry = Entry()
        entry.save(update_fields=[])
        self.assertIsNone(entry.pk)
        entry.save()
        move.assert_called_once_with(2, -1, "change", "default", 9)
        move.reset_mock()
        Entry.objects.using.return_value.filter.return_value.values.return_value.first.return_value = {
            "child_id": 1,
            "inventory_stock_id": 2,
            "reusable": False,
        }
        entry.save(update_fields=["notes"])
        move.assert_not_called()
        entry.reusable = True
        entry.save(update_fields=["notes"])
        move.assert_not_called()
        entry.save(update_fields=["reusable"])
        move.assert_called_once_with(2, 1, "restore", "default", 9)
        move.reset_mock()
        entry.reusable = False
        entry.child_id = 3
        select.return_value = 4
        entry.save(update_fields=["child"])
        self.assertEqual(move.call_count, 2)
        tracking.connect()


class ApiTests(SimpleTestCase):
    def test_error_mapping_and_endpoints(self):
        from ninja.errors import HttpError

        for error, status in [
            (PermissionDenied(), 403),
            (api.Child.DoesNotExist(), 404),
            (ValidationError("bad"), 400),
        ]:
            with self.assertRaises(HttpError) as caught:
                api.invoke(Mock(side_effect=error))
            self.assertEqual(caught.exception.status_code, status)
        with patch.object(api, "services") as service:
            request = NS(user=Mock(), META={})
            service.summary.return_value = {
                "current_size": "size_03",
                "alert_days": 3,
                "sizes": [],
            }
            api.inventory(request, 1)
            api.profile(request, 1, api.ProfileInput(size="size_03", alert_days=3))
            api.stock(
                request, 1, api.StockInput(size="size_03", quantity=2, operation="add")
            )
            self.assertEqual(service.summary.call_count, 3)
        with patch.object(alerts, "active_alerts", return_value={"alerts": []}):
            self.assertEqual(api.alerts(NS(user=Mock()))["alerts"], [])


class AlertTests(SimpleTestCase):
    def setUp(self):
        self.state = {
            "status": "low",
            "current_size": "size_03",
            "balance": 24,
            "days_remaining": 3.0,
        }
        self.alert = NS(
            child_id=1,
            status="ok",
            size="size_03",
            revision=1,
            updated_at=NOW,
            save=Mock(),
        )

    def test_localized_messages(self):
        for status, days in [("empty", None), ("low", None), ("low", 1), ("low", 3)]:
            self.assertTrue(
                alerts.message(self.state | {"status": status, "days_remaining": days})
            )

    @patch("core.models.Child")
    @patch.object(alerts, "DiaperStockMovement")
    @patch.object(alerts, "DiaperInventoryAlert")
    @patch.object(alerts, "projection")
    def test_refresh_latches_until_current_size_replenishment(
        self, projection, model, movement, child
    ):
        projection.return_value = self.state
        model.objects.get_or_create.return_value = self.alert, False
        movement.objects.filter.return_value.exists.return_value = False
        first, state = alerts.refresh.__wrapped__(1)
        self.assertEqual(first.status, "low")
        self.assertEqual(first.revision, 2)
        self.state["status"] = "ok"
        alerts.refresh.__wrapped__(1)
        self.assertEqual(first.status, "low")
        movement.objects.filter.return_value.exists.return_value = True
        alerts.refresh.__wrapped__(1)
        self.assertEqual(first.status, "ok")
        alerts.refresh.__wrapped__(1)
        self.state.update(status="empty", balance=0)
        alerts.refresh.__wrapped__(1)
        self.assertEqual(first.status, "empty")
        movement.objects.filter.return_value.exists.return_value = False
        alerts.refresh.__wrapped__(1)
        self.assertEqual(first.status, "empty")
        self.state.update(status="unconfigured", current_size=None)
        alerts.refresh.__wrapped__(1)
        self.assertEqual(first.status, "ok")

    @patch.object(alerts, "authorize")
    @patch.object(alerts, "DiaperProfile")
    @patch.object(alerts, "refresh")
    def test_active_alerts_and_payload(self, refresh, profiles, authorize):
        profiles.objects.values_list.return_value = [1, 2]
        self.alert.status = "low"
        refresh.side_effect = [(self.alert, self.state), (NS(status="ok"), {})]
        rows = alerts.active_alerts(Mock())["alerts"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["key"], "diaper:1:1")
        with patch.object(alerts, "DiaperInventoryAlert") as model:
            self.assertTrue(alerts.current_delivery(NS(payload={})))
            self.assertFalse(
                alerts.current_delivery(NS(payload={"title": "a"}, event_key="invalid"))
            )
            model.objects.filter.return_value.exists.return_value = True
            self.assertTrue(
                alerts.current_delivery(
                    NS(payload={"title": "a"}, event_key="diaper:1:1")
                )
            )

    @patch.object(alerts, "NotificationDelivery")
    @patch.object(alerts, "eligible")
    @patch.object(alerts, "PushSubscription")
    @patch.object(alerts, "DiaperProfile")
    @patch.object(alerts, "refresh")
    def test_enqueue_authorized_devices_once(
        self, refresh, profiles, subs, eligible, delivery
    ):
        profiles.objects.values_list.return_value = [1, 2]
        self.alert.status = "low"
        refresh.side_effect = [(NS(status="ok"), {}), (self.alert, self.state)]
        subs.objects.filter.return_value.select_related.return_value = [
            NS(language="en"),
            NS(language="en"),
        ]
        eligible.side_effect = [False, True]
        alerts.enqueue_diaper_alerts()
        self.assertEqual(delivery.objects.get_or_create.call_count, 1)
        self.assertEqual(
            delivery.objects.get_or_create.call_args.kwargs["event_key"], "diaper:1:1"
        )

    def test_migrations_are_additive(self):
        from importlib import import_module
        from django.db.migrations import AddField, CreateModel, AddConstraint

        for name in [
            "core.migrations.0058_diaperstock_diaperchange_inventory_stock_and_more",
            "core.migrations.0059_diaperinventoryalert",
            "notifications.migrations.0002_notificationdelivery_payload_and_more",
        ]:
            migration = import_module(name).Migration
            self.assertTrue(
                all(
                    isinstance(op, (AddField, CreateModel, AddConstraint))
                    for op in migration.operations
                )
            )


class RegionalCatalogTests(SimpleTestCase):
    def test_locale_region_fallback_and_explicit_mapping(self):
        from core.diaper_inventory import regional_catalog, REGIONAL_SIZE_LABELS

        for language in (None, "pt-BR", "pt_BR", "en-US", "en"):
            region, labels = regional_catalog(language)
            self.assertEqual(region, "BR")
            self.assertEqual(labels["size_03"], "P")
        with patch.dict(
            REGIONAL_SIZE_LABELS, {"XX": {"size_03": "Manufacturer-specific size"}}
        ):
            self.assertEqual(regional_catalog("en-XX")[0], "XX")


class InventoryWiringTests(SimpleTestCase):
    def test_translated_workspace_messages_and_router_registration(self):
        from dashboard.workspace.i18n import messages
        from api_v2.api import api as registered_api

        self.assertIn("Diaper inventory", messages())
        self.assertIn("Quantity", messages())
        paths = registered_api.get_openapi_schema()["paths"]
        self.assertIn("/api/v2/diaper-inventory/alerts/", paths)
