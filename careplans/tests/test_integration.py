import json
from datetime import date, timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from core.models import Child
from careplans.models import CalendarEvent, MedicationTreatment


class CalendarTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "calendar-admin", password="test"
        )
        self.child = Child.objects.create(
            first_name="Baby", birth_date=date(2026, 1, 1)
        )
        self.client.force_login(self.user)

    def test_create_edit_cancel_and_three_day_limits(self):
        now = timezone.now()
        values = {
            "child": self.child.pk,
            "title": "Visit",
            "start": (now + timedelta(days=1)).isoformat(),
            "location": "Clinic",
        }
        url = "/api/v2/workspace/resources/events/"
        result = self.client.post(url, {"values": json.dumps(values)})
        self.assertEqual(result.status_code, 200, result.content)
        pk = result.json()["id"]
        CalendarEvent.objects.create(
            child=self.child, title="Outside", start=now + timedelta(days=4)
        )
        MedicationTreatment.objects.create(
            child=self.child,
            name="Medicine",
            dosage=1,
            dosage_unit="ml",
            instructions="Instructions",
            start=now,
            interval_minutes=1440,
            time_zone="UTC",
        )
        agenda = self.client.get("/api/v2/upcoming/").json()
        self.assertEqual([event["title"] for event in agenda["events"]], ["Visit"])
        self.assertEqual(len(agenda["doses"]), 1)
        expanded = self.client.get("/api/v2/upcoming/", {"dose_days": "3"})
        self.assertEqual(expanded.status_code, 200, expanded.content)
        self.assertEqual(len(expanded.json()["doses"]), 3)
        self.assertEqual(
            self.client.get("/api/v2/upcoming/", {"dose_days": "4"}).status_code, 422
        )
        response = self.client.post(
            url + f"{pk}/", {"values": json.dumps({**values, "cancelled": True})}
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.client.get("/api/v2/upcoming/").json()["events"], [])
        self.client.logout()
        self.assertEqual(self.client.get("/api/v2/upcoming/").status_code, 401)

    def test_treatment_interval_hours_round_trip_and_validation(self):
        values = {
            "child": self.child.pk,
            "name": "Medicine",
            "dosage": "1",
            "dosage_unit": "ml",
            "instructions": "Instructions",
            "start": "2026-11-29T12:00:00+00:00",
            "time_zone": "UTC",
            "interval_value": "8",
            "interval_unit": "hours",
        }
        url = "/api/v2/workspace/resources/treatments/"
        response = self.client.post(url, {"values": json.dumps(values)})
        self.assertEqual(response.status_code, 200, response.content)
        pk = response.json()["id"]
        self.assertEqual(MedicationTreatment.objects.get(pk=pk).interval_minutes, 480)
        detail = self.client.get(url + str(pk) + "/").json()
        fields = {field["name"]: field for field in detail["fields"]}
        self.assertEqual(fields["interval_value"]["value"], "8")
        self.assertEqual(fields["interval_unit"]["value"], "hours")
        self.assertNotIn("interval_minutes", fields)
        for amount, unit, expected in [("30", "minutes", 30), ("1.5", "hours", 90)]:
            response = self.client.post(
                url + str(pk) + "/",
                {
                    "values": json.dumps(
                        {
                            **values,
                            "interval_value": amount,
                            "interval_unit": unit,
                        }
                    )
                },
            )
            self.assertEqual(response.status_code, 200, response.content)
            self.assertEqual(
                MedicationTreatment.objects.get(pk=pk).interval_minutes, expected
            )
        for changes in [
            {"interval_value": "0"},
            {"interval_value": "-1"},
            {"interval_unit": "days"},
            {"interval_unit": ""},
            {"interval_value": "0.5", "interval_unit": "minutes"},
            {"daily_times": "08:00"},
            {"interval_value": "NaN"},
        ]:
            response = self.client.post(
                url, {"values": json.dumps({**values, **changes})}
            )
            self.assertEqual(response.status_code, 422, response.content)
        daily = {**values, "interval_value": "", "daily_times": "08:00"}
        response = self.client.post(url, {"values": json.dumps(daily)})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertIsNone(
            MedicationTreatment.objects.get(pk=response.json()["id"]).interval_minutes
        )

    def test_treatment_accepts_missing_or_empty_instructions(self):
        values = {
            "child": self.child.pk,
            "name": "Medicine",
            "dosage": "1",
            "dosage_unit": "ml",
            "start": "2026-11-29T12:00:00+00:00",
            "time_zone": "UTC",
            "interval_value": "8",
            "interval_unit": "hours",
        }
        url = "/api/v2/workspace/resources/treatments/"
        for extra in ({}, {"instructions": ""}):
            response = self.client.post(
                url, {"values": json.dumps({**values, **extra})}
            )
            self.assertEqual(response.status_code, 200, response.content)
            pk = response.json()["id"]
            self.assertEqual(MedicationTreatment.objects.get(pk=pk).instructions, "")
            detail = self.client.get(url + str(pk) + "/").json()
            field = next(
                item for item in detail["fields"] if item["name"] == "instructions"
            )
            self.assertFalse(field["required"])
            response = self.client.post(
                url + str(pk) + "/",
                {
                    "values": json.dumps(
                        {
                            **values,
                            "instructions": "Saved directions",
                        }
                    )
                },
            )
            self.assertEqual(response.status_code, 200, response.content)
            self.assertEqual(
                MedicationTreatment.objects.get(pk=pk).instructions, "Saved directions"
            )

    def test_calendar_confirmation_and_duplicate_protection(self):
        from uuid import uuid4
        from unittest.mock import patch
        from careplans.administrations import signature
        from careplans.models import DoseAdministration
        from core.models import Medication

        now = timezone.now().replace(microsecond=0)
        treatment = MedicationTreatment.objects.create(
            child=self.child,
            name="Medicine",
            dosage=1,
            dosage_unit="ml",
            instructions="",
            start=now - timedelta(hours=2),
            interval_minutes=60,
            time_zone="UTC",
        )
        scheduled = treatment.start
        payload = {
            "scheduled_at": scheduled.isoformat(),
            "expected_signature": signature(treatment),
            "request_key": str(uuid4()),
            "time_mode": "now",
        }
        url = f"/api/v2/treatments/{treatment.pk}/confirm/"
        with patch("careplans.administrations.timezone.now", return_value=now):
            response = self.client.post(
                url, data=json.dumps(payload), content_type="application/json"
            )
        self.assertEqual(response.status_code, 200, response.content)
        saved = response.json()
        self.assertEqual(Medication.objects.get(pk=saved["medication_id"]).time, now)
        retry = self.client.post(
            url, data=json.dumps(payload), content_type="application/json"
        )
        self.assertEqual(retry.json(), saved)
        self.assertEqual(Medication.objects.count(), 1)
        self.assertEqual(DoseAdministration.objects.count(), 1)
        conflict = self.client.post(
            url,
            data=json.dumps({**payload, "request_key": str(uuid4())}),
            content_type="application/json",
        )
        self.assertEqual(conflict.status_code, 409)
        month = self.client.get(
            "/api/v2/calendar/",
            {"year": now.year, "month": now.month, "child_id": self.child.pk},
        )
        self.assertEqual(month.status_code, 200, month.content)
        all_doses = [dose for day in month.json()["days"] for dose in day["doses"]]
        self.assertEqual(
            sum(dose["medication_id"] == saved["medication_id"] for dose in all_doses),
            1,
        )
        # Closing a treatment does not remove its recorded administrations.
        treatment.cancelled = True
        treatment.save()
        month = self.client.get(
            "/api/v2/calendar/", {"year": now.year, "month": now.month}
        )
        self.assertTrue(
            any(
                dose["taken_at"]
                for day in month.json()["days"]
                for dose in day["doses"]
            )
        )
        delete = self.client.post(
            f"/api/v2/workspace/resources/medication/{saved['medication_id']}/delete/",
            data=json.dumps({"confirmation": ""}),
            content_type="application/json",
        )
        self.assertEqual(delete.status_code, 422)
        self.assertEqual(
            self.client.get(
                "/api/v2/calendar/", {"year": 2026, "month": 13}
            ).status_code,
            422,
        )

    def test_confirmation_rollback_explicit_time_and_permissions(self):
        from uuid import uuid4
        from unittest.mock import patch
        from careplans.administrations import signature
        from careplans.models import DoseAdministration
        from core.models import Medication
        from django.contrib.auth.models import Permission

        now = timezone.now().replace(microsecond=0)
        treatment = MedicationTreatment.objects.create(
            child=self.child,
            name="Medicine",
            dosage=1,
            dosage_unit="ml",
            start=now - timedelta(hours=2),
            interval_minutes=60,
            time_zone="UTC",
        )
        payload = {
            "scheduled_at": treatment.start.isoformat(),
            "expected_signature": signature(treatment),
            "request_key": str(uuid4()),
            "time_mode": "explicit",
            "taken_at": (now - timedelta(hours=1)).isoformat(),
        }
        url = f"/api/v2/treatments/{treatment.pk}/confirm/"
        with patch.object(
            DoseAdministration.objects,
            "create",
            side_effect=RuntimeError("storage unavailable"),
        ):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    url, data=json.dumps(payload), content_type="application/json"
                )
        self.assertEqual(Medication.objects.count(), 0)
        response = self.client.post(
            url, data=json.dumps(payload), content_type="application/json"
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(
            Medication.objects.get(pk=response.json()["medication_id"]).time,
            now - timedelta(hours=1),
        )
        user = get_user_model().objects.create_user("restricted", password="test")
        self.client.force_login(user)
        self.assertEqual(
            self.client.get(
                "/api/v2/calendar/", {"year": now.year, "month": now.month}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                url, data=json.dumps(payload), content_type="application/json"
            ).status_code,
            403,
        )
        user.user_permissions.add(
            Permission.objects.get(
                codename="view_child", content_type__app_label="core"
            ),
            Permission.objects.get(
                codename="view_calendarevent", content_type__app_label="careplans"
            ),
        )
        response = self.client.get(
            "/api/v2/calendar/", {"year": now.year, "month": now.month}
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(any(day["doses"] for day in response.json()["days"]))
