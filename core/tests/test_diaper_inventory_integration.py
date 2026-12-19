from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import TestCase
from django.utils import timezone
from core.models import Child, DiaperChange
from core.diaper_inventory_models import (
    DiaperStock,
    DiaperSizeHistory,
    DiaperProfile,
    DiaperStockMovement,
)
from core.diaper_inventory_services import configure, adjust, summary
from notifications.diaper_alerts import active_alerts, refresh


class InventoryIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "inventory", password="test"
        )
        self.child = Child.objects.create(
            first_name="Inventory", birth_date="2026-01-01"
        )
        self.now = timezone.now()
        self.old = DiaperChange.objects.create(
            child=self.child, wet=True, solid=False, time=self.now - timedelta(days=2)
        )
        configure(self.user, self.child.pk, "size_03", 3)
        adjust(self.user, self.child.pk, "size_03", 24, "add")

    def change(self, **kwargs):
        return DiaperChange.objects.create(
            child=self.child, wet=True, solid=False, **kwargs
        )

    def balance(self, size="size_03"):
        return DiaperStock.objects.get(child=self.child, size=size).balance

    def test_reusable_toggles_do_not_consume_twice(self):
        self.old.delete()
        before = summary(self.user, self.child.pk)["daily_average"]
        self.assertIsNone(before)
        entry = self.change(reusable=True)
        self.assertEqual(self.balance(), 24)
        self.assertEqual(summary(self.user, self.child.pk)["daily_average"], before)
        entry.reusable = False
        entry.save(update_fields=["reusable"])
        entry.save()
        self.assertEqual(self.balance(), 23)
        configure(self.user, self.child.pk, "size_04", 3)
        entry.reusable = True
        entry.save(update_fields=["notes"])
        self.assertEqual(self.balance(), 23)
        entry.save()
        entry.save()
        self.assertEqual(self.balance(), 24)
        entry.delete()
        self.assertEqual(self.balance(), 24)

    def test_create_edit_delete_and_size_change(self):
        entry = self.change()
        self.assertEqual(self.balance(), 23)
        entry.notes = "Updated"
        entry.save()
        self.assertEqual(self.balance(), 23)
        configure(self.user, self.child.pk, "size_04", 3)
        adjust(self.user, self.child.pk, "size_04", 80, "add")
        entry.delete()
        self.assertEqual(self.balance(), 24)
        self.assertEqual(self.balance("size_04"), 80)
        self.assertEqual(DiaperSizeHistory.objects.count(), 2)

    def test_legacy_deletion_and_backdated_entries_do_not_restore_or_debit(self):
        self.old.delete()
        self.change(time=self.now - timedelta(days=1)).delete()
        self.assertEqual(self.balance(), 24)

    def test_zero_stock_still_records_and_queryset_delete_restores(self):
        adjust(self.user, self.child.pk, "size_03", 0, "set", "Counted")
        entry = self.change()
        self.assertEqual(self.balance(), -1)
        self.assertEqual(summary(self.user, self.child.pk)["status"], "empty")
        DiaperChange.objects.filter(pk=entry.pk).delete()
        self.assertEqual(self.balance(), 0)

    def test_rollback_includes_record_balance_and_movement(self):
        before = DiaperStockMovement.objects.count()
        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                self.change()
                raise RuntimeError()
        self.assertEqual(self.balance(), 24)
        self.assertEqual(DiaperStockMovement.objects.count(), before)

    def test_move_child_restores_old_and_debits_new(self):
        other = Child.objects.create(first_name="Other", birth_date="2026-01-01")
        configure(self.user, other.pk, "size_04", 2)
        entry = self.change()
        entry.child = other
        entry.save()
        self.assertEqual(self.balance(), 24)
        self.assertEqual(DiaperStock.objects.get(child=other).balance, -1)

    def test_summary_uses_only_current_stock_and_seven_day_window(self):
        for days in range(1, 15):
            for index in range(8):
                self.change(time=self.now - timedelta(days=days, minutes=index))
        adjust(self.user, self.child.pk, "size_04", 80, "add")
        state = summary(self.user, self.child.pk)
        self.assertEqual(state["available"], 24)
        self.assertIsNotNone(state["estimated_end"])
        self.assertEqual(state["sample_days"], 7)
        self.assertGreater(state["daily_average"], 0)
        self.assertLessEqual(state["daily_average"], 8)

    def test_size_switch_keeps_rate_and_other_stock_without_waiting(self):
        adjust(self.user, self.child.pk, "size_03", 47, "set", "Existing stock")
        adjust(self.user, self.child.pk, "size_04", 106, "set", "Existing stock")
        before = summary(self.user, self.child.pk)
        self.assertTrue(before["sufficient_data"])
        configure(self.user, self.child.pk, "size_04", 3)
        after = summary(self.user, self.child.pk)
        self.assertAlmostEqual(
            before["daily_average"], after["daily_average"], places=4
        )
        self.assertEqual(after["available"], 106)
        self.assertEqual(self.balance("size_03"), 47)
        self.assertAlmostEqual(after["days_remaining"], 106 / after["daily_average"])
        entry = self.change()
        self.assertEqual(self.balance("size_04"), 105)
        self.assertEqual(self.balance("size_03"), 47)
        entry.notes = "No second debit"
        entry.save()
        self.assertEqual(self.balance("size_04"), 105)

    def test_alert_episode_dedup_and_empty_transition(self):
        adjust(self.user, self.child.pk, "size_03", 0, "set", "Counted")
        first = active_alerts(self.user)["alerts"][0]
        self.assertEqual(first["key"], active_alerts(self.user)["alerts"][0]["key"])
        adjust(self.user, self.child.pk, "size_03", 30, "add")
        self.assertEqual(active_alerts(self.user)["alerts"], [])
        adjust(self.user, self.child.pk, "size_03", 0, "set", "Counted")
        self.assertNotEqual(first["key"], active_alerts(self.user)["alerts"][0]["key"])

    def test_api_permissions_and_csrf(self):
        path = f"/api/v2/children/{self.child.pk}/diaper-inventory/"
        self.assertEqual(self.client.get(path).status_code, 401)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(
            self.client.post(
                path + "profile/",
                {"size": "invalid", "alert_days": 3},
                content_type="application/json",
            ).status_code,
            400,
        )
        reader = get_user_model().objects.create_user("reader")
        self.client.force_login(reader)
        self.assertEqual(self.client.get(path).status_code, 403)

    def test_child_cascade_and_noop_save(self):
        entry = self.change()
        entry.save(update_fields=[])
        self.assertEqual(self.balance(), 23)
        self.child.delete()
        self.assertFalse(DiaperStock.objects.exists())

    def test_strict_stock_input_and_csrf(self):
        from django.test import Client

        self.client.force_login(self.user)
        path = f"/api/v2/children/{self.child.pk}/diaper-inventory/stock/"
        for quantity in (True, 1.5, -1, 1000001):
            self.assertEqual(
                self.client.post(
                    path,
                    {"size": "size_03", "quantity": quantity, "operation": "add"},
                    content_type="application/json",
                ).status_code,
                422,
            )
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.user)
        self.assertEqual(
            protected.post(
                path,
                {"size": "size_03", "quantity": 1, "operation": "add"},
                content_type="application/json",
            ).status_code,
            403,
        )

    def test_alert_is_not_cleared_by_other_sizes_or_changed_consumption(self):
        from notifications.diaper_alerts import active_alerts

        adjust(self.user, self.child.pk, "size_03", 0, "set", "Counted")
        key = active_alerts(self.user)["alerts"][0]["key"]
        adjust(self.user, self.child.pk, "size_04", 80, "add")
        self.assertEqual(active_alerts(self.user)["alerts"][0]["key"], key)
        adjust(self.user, self.child.pk, "size_03", 80, "add")
        self.assertEqual(active_alerts(self.user)["alerts"], [])

    def test_stale_second_delete_does_not_restore_twice(self):
        entry = self.change()
        stale = DiaperChange.objects.get(pk=entry.pk)
        entry.delete()
        stale.delete()
        self.assertEqual(self.balance(), 24)
        self.assertEqual(
            DiaperStockMovement.objects.filter(reason="restore").count(), 1
        )

    def test_database_rejects_invalid_alert_threshold(self):
        from django.db import IntegrityError

        with self.assertRaises(IntegrityError), transaction.atomic():
            DiaperProfile.objects.filter(child=self.child).update(alert_days=366)


from concurrent.futures import ThreadPoolExecutor
from django.db import connection, close_old_connections
from django.test import TransactionTestCase
from unittest import skipUnless


@skipUnless(connection.vendor == "postgresql", "Requires isolated PostgreSQL")
class InventoryConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser("parallel-inventory")
        self.child = Child.objects.create(
            first_name="Parallel", birth_date="2026-01-01"
        )
        configure(self.user, self.child.pk, "size_03", 3)
        adjust(self.user, self.child.pk, "size_03", 24, "add")

    def parallel(self, action):
        def isolated(_):
            close_old_connections()
            try:
                return action()
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as workers:
            return list(workers.map(isolated, range(2)))

    def test_parallel_changes_and_stale_deletes_preserve_balance(self):
        child_id = self.child.pk
        ids = self.parallel(
            lambda: DiaperChange.objects.create(
                child_id=child_id, wet=True, solid=False
            ).pk
        )
        self.assertEqual(DiaperStock.objects.get(child=self.child).balance, 22)
        from threading import Barrier

        barrier = Barrier(2)

        def remove_same_record():
            entry = DiaperChange.objects.get(pk=ids[0])
            barrier.wait(timeout=10)
            entry.delete()

        self.parallel(remove_same_record)
        self.assertEqual(DiaperStock.objects.get(child=self.child).balance, 23)
        self.assertEqual(
            DiaperStockMovement.objects.filter(reason="restore").count(), 1
        )

    def test_parallel_additions_are_not_lost(self):
        self.parallel(lambda: adjust(self.user, self.child.pk, "size_03", 10, "add"))
        self.assertEqual(DiaperStock.objects.get(child=self.child).balance, 44)
