from datetime import timedelta
from uuid import uuid4
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, Client
from django.utils import timezone
from careplans.models import DoseAdministration, MedicationTreatment
from careplans.administrations import confirm_dose, signature, DoseConflict
from core.models import Child, Medication


class SkipIntegration(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "skip-test", "skip@example.invalid", "synthetic"
        )
        self.child = Child.objects.create(first_name="Test", birth_date="2026-01-01")
        self.at = timezone.now() - timedelta(hours=1)
        self.treatment = MedicationTreatment.objects.create(
            child=self.child,
            name="Synthetic",
            dosage=1,
            dosage_unit="ml",
            start=self.at,
            interval_minutes=60,
            time_zone="UTC",
        )
        self.payload = dict(
            scheduled_at=self.at.isoformat(),
            expected_signature=signature(self.treatment),
            request_key=str(uuid4()),
        )
        self.client.force_login(self.user)

    def test_skip_replay_conflict_history_and_permissions(self):
        path = f"/api/v2/treatments/{self.treatment.pk}/skip/"
        response = self.client.post(path, self.payload, content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["status"], "skipped")
        self.assertEqual(
            self.client.post(
                path, self.payload, content_type="application/json"
            ).json(),
            response.json(),
        )
        self.assertEqual(DoseAdministration.objects.count(), 1)
        self.assertEqual(Medication.objects.count(), 0)
        conflict = self.client.post(
            path,
            {**self.payload, "request_key": str(uuid4())},
            content_type="application/json",
        )
        self.assertEqual(conflict.status_code, 409)
        confirmation = self.client.post(
            path.replace("skip/", "confirm/"),
            {**self.payload, "time_mode": "now"},
            content_type="application/json",
        )
        self.assertEqual(confirmation.status_code, 409)
        agenda = self.client.get(
            "/api/v2/calendar/",
            {"year": self.at.year, "month": self.at.month, "child_id": self.child.pk},
        ).json()
        row = next(
            row
            for day in agenda["days"]
            for row in day["doses"]
            if row["status"] == "skipped"
        )
        self.assertFalse(row["can_confirm"])
        self.assertFalse(row["can_skip"])
        self.assertIsNone(row["taken_at"])
        self.assertEqual(row["skipped_at"], response.json()["recorded_at"])
        denied = Client(enforce_csrf_checks=True)
        denied.force_login(self.user)
        self.assertEqual(
            denied.post(
                path, self.payload, content_type="application/json"
            ).status_code,
            403,
        )
        viewer = get_user_model().objects.create_user("skip-viewer")
        self.client.force_login(viewer)
        self.assertEqual(
            self.client.post(
                path, self.payload, content_type="application/json"
            ).status_code,
            403,
        )

    def test_given_cannot_be_skipped_and_constraint(self):
        confirm_dose(
            self.user,
            self.treatment.pk,
            self.at,
            signature(self.treatment),
            uuid4(),
            "now",
        )
        with self.assertRaises(DoseConflict):
            confirm_dose(
                self.user,
                self.treatment.pk,
                self.at,
                signature(self.treatment),
                uuid4(),
                "now",
                status="skipped",
            )
        for values in [
            dict(status="skipped", medication=Medication.objects.first()),
            dict(status="given", medication=None),
        ]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                DoseAdministration.objects.create(
                    treatment=self.treatment,
                    scheduled_at=self.at + timedelta(hours=2),
                    request_key=uuid4(),
                    time_mode="now",
                    **values,
                )


from django.db import connection, close_old_connections
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from unittest import skipUnless
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier


class SkipUpgradeIntegration(TransactionTestCase):
    def test_existing_administration_survives_upgrade(self):
        child = Child.objects.create(first_name="Upgrade", birth_date="2026-01-01")
        medication = Medication.objects.create(
            child=child, name="Old", dosage=1, dosage_unit="ml", time=timezone.now()
        )
        executor = MigrationExecutor(connection)
        old = [("careplans", "0004_doseadministration")]
        latest = [("careplans", "0005_doseadministration_status_and_more")]
        executor.migrate(old)
        try:
            apps = executor.loader.project_state(old).apps
            treatment = apps.get_model(
                "careplans", "MedicationTreatment"
            ).objects.create(
                child_id=child.pk,
                name="Old",
                dosage=1,
                dosage_unit="ml",
                start=medication.time,
                interval_minutes=60,
                time_zone="UTC",
            )
            entry = apps.get_model("careplans", "DoseAdministration").objects.create(
                treatment=treatment,
                medication_id=medication.pk,
                scheduled_at=medication.time,
                request_key=uuid4(),
                time_mode="now",
            )
        finally:
            MigrationExecutor(connection).migrate(latest)
        outcome = DoseAdministration.objects.get(pk=entry.pk)
        self.assertEqual(outcome.status, "given")
        self.assertEqual(outcome.medication_id, medication.pk)


@skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locking")
class SkipConcurrencyIntegration(TransactionTestCase):
    def test_competing_given_and_skipped_outcomes_commit_only_once(self):
        user = get_user_model().objects.create_superuser(
            "race", "race@example.invalid", "synthetic"
        )
        child = Child.objects.create(first_name="Race", birth_date="2026-01-01")
        at = timezone.now() - timedelta(hours=1)
        treatment = MedicationTreatment.objects.create(
            child=child,
            name="Race",
            dosage=1,
            dosage_unit="ml",
            start=at,
            interval_minutes=60,
            time_zone="UTC",
        )
        version = signature(treatment)
        barrier = Barrier(2)

        def record(status):
            close_old_connections()
            try:
                actor = get_user_model().objects.get(pk=user.pk)
                barrier.wait(timeout=10)
                try:
                    return confirm_dose(
                        actor, treatment.pk, at, version, uuid4(), "now", status=status
                    )["status"]
                except DoseConflict:
                    return "conflict"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(record, ["given", "skipped"]))
        self.assertEqual(outcomes.count("conflict"), 1)
        self.assertEqual(DoseAdministration.objects.count(), 1)
        winner = DoseAdministration.objects.get()
        self.assertEqual(Medication.objects.count(), int(winner.status == "given"))
