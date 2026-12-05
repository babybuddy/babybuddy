"""Persistence, legacy, permissions and transport regressions (not unit coverage)."""

import json
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction
from django.test import TestCase, Client
from django.utils import timezone
from core.models import Child, Feeding, Pumping
from core.admin import PumpingImportExportResource, FeedingImportExportResource
from api.serializers import PumpingSerializer, FeedingSerializer
from dashboard.breast_side import latest_breast
from dashboard.workspace.resources import save_entry, InvalidForm
from tablib import Dataset


class BreastSideIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "side-tests", password="local-tests"
        )
        self.child = Child.objects.create(
            first_name="Example", last_name="Child", birth_date="2026-01-01"
        )
        self.start = timezone.now() - timedelta(days=3)
        self.end = self.start + timedelta(minutes=10)
        self.base = dict(child=self.child, start=self.start, end=self.end)
        self.values = dict(
            child=str(self.child.pk),
            start=self.start.isoformat(),
            end=self.end.isoformat(),
        )
        self.client.force_login(self.user)

    def test_workspace_roundtrip_and_validation(self):
        result = save_entry(
            self.user,
            "pumping",
            {
                **self.values,
                "amount_mode": "sides",
                "left_amount": "40",
                "right_amount": "60",
            },
        )
        row = Pumping.objects.get(pk=result["id"])
        self.assertEqual((row.amount, row.left_amount, row.right_amount), (100, 40, 60))
        with self.assertRaises(InvalidForm):
            save_entry(
                self.user,
                "pumping",
                {
                    **self.values,
                    "amount_mode": "sides",
                    "left_amount": "-1",
                    "right_amount": "2",
                },
                pk=row.pk,
            )
        row.refresh_from_db()
        self.assertEqual(row.amount, 100)
        result = save_entry(
            self.user,
            "feedings",
            {
                **self.values,
                "type": "breast milk",
                "method": "both breasts",
                "last_breast": "right",
            },
        )
        row = Feeding.objects.get(pk=result["id"])
        self.assertEqual(row.last_breast, "right")
        response = self.client.get("/api/v2/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["children"][0]["breastfeeding"]["side"], "right"
        )
        result = self.client.get(
            "/api/v2/workspace/resources/pumping/%s/" % Pumping.objects.first().pk
        )
        # The existing generic workspace contract exposes the additive form fields.
        self.assertEqual(result.status_code, 200)
        self.assertIn(
            "left_amount", [field["name"] for field in result.json()["fields"]]
        )

    def test_legacy_patch_preserves_notes_and_clears_total_breakdown(self):
        row = Pumping.objects.create(
            **self.base, amount=100, left_amount=40, right_amount=60
        )
        serializer = PumpingSerializer(
            instance=row, data={"notes": "updated"}, partial=True
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        row.refresh_from_db()
        self.assertEqual(row.left_amount, 40)
        serializer = PumpingSerializer(instance=row, data={"amount": 75}, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        row.refresh_from_db()
        self.assertEqual(
            (row.amount, row.left_amount, row.right_amount), (75, None, None)
        )
        self.assertNotIn("left_amount", PumpingSerializer(row).data)
        feeding = Feeding.objects.create(
            **self.base, type="breast milk", method="both breasts", last_breast="right"
        )
        serializer = FeedingSerializer(
            instance=feeding, data={"method": "left breast"}, partial=True
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        feeding.refresh_from_db()
        self.assertEqual(feeding.last_breast, "left")
        serializer = FeedingSerializer(
            instance=feeding, data={"method": "bottle"}, partial=True
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        feeding.refresh_from_db()
        self.assertIsNone(feeding.last_breast)

    def test_summary_backdating_unknown_ties_edits_and_deletion(self):
        first = Feeding.objects.create(
            **self.base, type="breast milk", method="left breast"
        )
        second = Feeding.objects.create(
            **self.base, type="breast milk", method="both breasts"
        )
        self.assertEqual(
            latest_breast(self.user, self.child.pk)["feeding_id"], second.pk
        )
        self.assertIsNone(latest_breast(self.user, self.child.pk)["side"])
        old = Feeding.objects.create(
            child=self.child,
            start=self.start - timedelta(days=1),
            end=self.end - timedelta(days=1),
            type="breast milk",
            method="right breast",
        )
        self.assertEqual(
            latest_breast(self.user, self.child.pk)["feeding_id"], second.pk
        )
        second.last_breast = "right"
        second.save()
        self.assertEqual(latest_breast(self.user, self.child.pk)["side"], "right")
        second.delete()
        self.assertEqual(
            latest_breast(self.user, self.child.pk)["feeding_id"], first.pk
        )
        Pumping.objects.create(**self.base, amount=100)
        self.assertEqual(
            latest_breast(self.user, self.child.pk)["feeding_id"], first.pk
        )
        old.end = self.end + timedelta(hours=1)
        old.save()
        self.assertEqual(latest_breast(self.user, self.child.pk)["feeding_id"], old.pk)

    def test_constraints_and_decimal_amounts(self):
        row = Pumping.objects.create(
            **self.base, amount=7, left_amount=0.1, right_amount=0.2
        )
        row.refresh_from_db()
        self.assertEqual(row.amount, 0.1 + 0.2)
        for changes in ({"left_amount": None}, {"amount": 10}, {"left_amount": -1}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Pumping.objects.filter(pk=row.pk).update(**changes)
        feeding = Feeding.objects.create(
            **self.base, type="breast milk", method="left breast"
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Feeding.objects.filter(pk=feeding.pk).update(last_breast="right")

    def test_import_export_and_legacy_columns(self):
        row = Pumping.objects.create(
            **self.base, amount=100, left_amount=40, right_amount=60
        )
        resource = PumpingImportExportResource()
        dataset = resource.export(Pumping.objects.filter(pk=row.pk))
        self.assertIn("left_amount", dataset.headers)
        result = resource.import_data(dataset, dry_run=True, raise_errors=True)
        self.assertFalse(result.has_errors())
        legacy = Dataset(headers=["id", "amount"])
        legacy.append([row.pk, 75])
        result = resource.import_data(legacy, dry_run=False, raise_errors=True)
        self.assertFalse(result.has_errors())
        row.refresh_from_db()
        self.assertEqual(
            (row.amount, row.left_amount, row.right_amount), (75, None, None)
        )

    def test_permissions_and_csrf(self):
        user = get_user_model().objects.create_user("reader")
        user.user_permissions.add(Permission.objects.get(codename="view_child"))
        self.client.force_login(user)
        response = self.client.get("/api/v2/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["children"][0]["breastfeeding"])
        from django.core.exceptions import PermissionDenied

        with self.assertRaises(PermissionDenied):
            save_entry(user, "pumping", {**self.values, "amount": 50})
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post(
            "/api/v2/workspace/resources/pumping/",
            {"values": json.dumps({**self.values, "amount": 50})},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Pumping.objects.exists())

    def test_timer_conversion_and_mode_switch(self):
        from core.models import Timer

        timer = Timer.objects.create(child=self.child, start=self.start, user=self.user)
        result = save_entry(
            self.user,
            "pumping",
            {
                **self.values,
                "amount_mode": "sides",
                "left_amount": "0",
                "right_amount": "60",
            },
            timer_id=timer.pk,
        )
        row = Pumping.objects.get(pk=result["id"])
        self.assertEqual(row.amount, 60)
        self.assertFalse(Timer.objects.filter(pk=timer.pk).exists())
        save_entry(
            self.user,
            "pumping",
            {**self.values, "amount_mode": "total", "amount": "75"},
            pk=row.pk,
        )
        row.refresh_from_db()
        self.assertEqual(
            (row.amount, row.left_amount, row.right_amount), (75, None, None)
        )
        with self.assertRaises(InvalidForm):
            save_entry(
                self.user,
                "pumping",
                {
                    **self.values,
                    "amount_mode": "sides",
                    "left_amount": "0",
                    "right_amount": "0",
                },
                pk=row.pk,
            )
        row.refresh_from_db()
        self.assertEqual(row.amount, 75)

    def test_child_permission_required_and_unknown_child(self):
        from django.core.exceptions import PermissionDenied

        user = get_user_model().objects.create_user("writer")
        user.user_permissions.add(Permission.objects.get(codename="add_pumping"))
        with self.assertRaises(PermissionDenied):
            save_entry(user, "pumping", {**self.values, "amount": 5})
        with self.assertRaises(InvalidForm):
            save_entry(
                self.user, "pumping", {**self.values, "child": "999999", "amount": 5}
            )
        self.assertFalse(Pumping.objects.exists())


from django.test import TransactionTestCase
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


class BreastSideMigrationTests(TransactionTestCase):
    def test_additive_migration_preserves_existing_totals_and_methods(self):
        executor = MigrationExecutor(connection)
        leaves = executor.loader.graph.leaf_nodes()
        old_target = [("core", "0043_alter_bmi_options_alter_feeding_options_and_more")]
        try:
            executor.migrate(old_target)
            apps = executor.loader.project_state(old_target).apps
            child = apps.get_model("core", "Child").objects.create(
                first_name="Migration", last_name="Example", birth_date="2026-01-01"
            )
            start = timezone.now() - timedelta(days=1)
            base = dict(
                child_id=child.pk, start=start, end=start + timedelta(minutes=10)
            )
            feeding = apps.get_model("core", "Feeding").objects.create(
                **base, type="breast milk", method="left breast"
            )
            pumping = apps.get_model("core", "Pumping").objects.create(
                **base, amount=123.45
            )
            executor = MigrationExecutor(connection)
            executor.migrate(leaves)
            new_feeding = Feeding.objects.get(pk=feeding.pk)
            new_pumping = Pumping.objects.get(pk=pumping.pk)
            self.assertEqual(new_feeding.method, "left breast")
            self.assertIsNone(new_feeding.last_breast)
            self.assertEqual(
                (new_pumping.amount, new_pumping.left_amount, new_pumping.right_amount),
                (123.45, None, None),
            )
        finally:
            MigrationExecutor(connection).migrate(leaves)
