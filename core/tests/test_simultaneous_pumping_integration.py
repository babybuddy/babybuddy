import json
from datetime import date, timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from core.models import Child, Feeding, Pumping, Timer


class SimultaneousPumpingIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "expression-test", password="test"
        )
        self.client.force_login(self.user)
        self.child = Child.objects.create(
            first_name="Synthetic", birth_date=date(2026, 1, 1)
        )
        end = timezone.now() - timedelta(minutes=2)
        self.values = dict(
            child=self.child.pk,
            start=(end - timedelta(minutes=10)).isoformat(),
            end=end.isoformat(),
            type="breast milk",
            method="left breast",
            simultaneous_pumping=True,
            pumping_side="right",
            pumping_method="passive",
            pumping_amount_ml=30,
        )

    def save(self, values=None, pk=None, **extra):
        return self.client.post(
            f'/api/v2/workspace/resources/feedings/{str(pk)+"/" if pk else ""}',
            {"values": json.dumps(values or self.values), **extra},
        )

    def test_atomic_creation_projection_edit_and_removal(self):
        response = self.save()
        self.assertEqual(response.status_code, 200, response.content)
        pk = response.json()["id"]
        feeding, row = Feeding.objects.get(pk=pk), Pumping.objects.get(feeding_id=pk)
        self.assertIsNone(feeding.amount)
        self.assertEqual(
            (row.amount, row.left_amount, row.right_amount, row.amount_unit),
            (30, 0, 30, "ml"),
        )
        self.assertEqual(row.duration.total_seconds(), 0)
        self.assertEqual(row.start, feeding.end)
        data = self.client.get(f"/api/v2/workspace/resources/feedings/{pk}/").json()
        fields = {f["name"]: f["value"] for f in data["fields"]}
        self.assertEqual(fields["pumping_amount_ml"], "30.0")
        self.assertTrue(fields["simultaneous_pumping"])
        result = self.save(
            {**self.values, "pumping_amount_ml": 45, "pumping_method": "active"}, pk
        )
        self.assertEqual(result.status_code, 200, result.content)
        row.refresh_from_db()
        self.assertEqual((row.amount, row.expression_method), (45, "active"))
        self.assertEqual(Pumping.objects.count(), 1)
        history = self.client.get("/api/v2/workspace/history/").json()["records"]
        self.assertEqual(len(history), 2)
        self.assertTrue(any("45" in str(record["details"]) for record in history))
        result = self.save({**self.values, "simultaneous_pumping": False}, pk)
        self.assertEqual(result.status_code, 200, result.content)
        self.assertEqual(Pumping.objects.count(), 0)
        self.assertEqual(Feeding.objects.count(), 1)

    def test_missing_option_legacy_edits_and_link_deletion(self):
        result = self.save()
        pk = result.json()["id"]
        legacy = {
            k: v
            for k, v in self.values.items()
            if not k.startswith("pumping_") and k != "simultaneous_pumping"
        }
        self.assertEqual(
            self.save({**legacy, "notes": "legacy edit"}, pk).status_code, 200
        )
        self.assertEqual(Pumping.objects.count(), 1)
        Feeding.objects.get(pk=pk).delete()
        self.assertIsNone(Pumping.objects.get().feeding_id)
        Pumping.objects.all().delete()
        self.assertEqual(self.save(legacy).status_code, 200)
        self.assertEqual(Pumping.objects.count(), 0)

    def test_failure_rolls_back_feeding_and_timer(self):
        timer = Timer.objects.create(
            child=self.child,
            user=self.user,
            start=timezone.now() - timedelta(minutes=20),
        )
        with patch("core.models.Pumping.save", side_effect=ValidationError("rejected")):
            result = self.save(timer_id=timer.pk)
        self.assertEqual(result.status_code, 422, result.content)
        self.assertEqual(Feeding.objects.count(), 0)
        self.assertEqual(Pumping.objects.count(), 0)
        self.assertTrue(Timer.objects.filter(pk=timer.pk).exists())
        result = self.save(timer_id=timer.pk)
        self.assertEqual(result.status_code, 200, result.content)
        self.assertFalse(Timer.objects.filter(pk=timer.pk).exists())
        result = self.save(timer_id=timer.pk)
        self.assertIn(result.status_code, (404, 422))
        self.assertEqual((Feeding.objects.count(), Pumping.objects.count()), (1, 1))

    def test_validation_and_permissions_do_not_partially_save(self):
        for patch_values in (
            {"pumping_side": "left"},
            {"pumping_amount_ml": 0},
            {"pumping_method": ""},
            {"type": "formula", "method": "bottle"},
        ):
            result = self.save({**self.values, **patch_values})
            self.assertEqual(result.status_code, 422, result.content)
        viewer = get_user_model().objects.create_user("limited", password="test")
        viewer.user_permissions.add(
            *Permission.objects.filter(codename__in=("add_feeding", "view_child"))
        )
        self.client.force_login(viewer)
        response = self.client.get("/api/v2/workspace/forms/feedings/")
        fields = {f["name"]: f for f in response.json()["fields"]}
        self.assertTrue(fields["simultaneous_pumping"]["disabled"])
        self.assertEqual(self.save().status_code, 403)
        self.assertEqual((Feeding.objects.count(), Pumping.objects.count()), (0, 0))

    def test_pumping_edit_preserves_link_invariants(self):
        self.assertEqual(self.save().status_code, 200)
        row = Pumping.objects.get()
        row.left_amount, row.right_amount = 30, 0
        with self.assertRaises(ValidationError):
            row.full_clean()
        row.left_amount, row.right_amount = 0, 30
        row.expression_method = "active"
        row.full_clean()
        row.save()
        self.assertEqual(Pumping.objects.get().expression_method, "active")
