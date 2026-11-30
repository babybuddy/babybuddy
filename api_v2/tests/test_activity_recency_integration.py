from datetime import date, datetime, timedelta, timezone
from django.contrib.auth import get_user_model
from django.test import TestCase
from core.models import Child, DiaperChange
from dashboard.activity_recency import latest_activities


class ActivityRecencyIntegrationTests(TestCase):
    def test_latest_per_child_excludes_future_and_is_not_limited_to_500_rows(self):
        now = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
        user = get_user_model().objects.create_superuser("recency")
        first = Child.objects.create(first_name="First", birth_date=date(2026, 1, 1))
        second = Child.objects.create(first_name="Second", birth_date=date(2026, 1, 1))
        old = now - timedelta(days=30)
        DiaperChange.objects.bulk_create(
            [
                DiaperChange(
                    child=first, time=now - timedelta(minutes=i), wet=True, solid=False
                )
                for i in range(501)
            ]
            + [
                DiaperChange(child=second, time=old, wet=True, solid=False),
                DiaperChange(
                    child=second, time=now + timedelta(days=1), wet=True, solid=False
                ),
            ]
        )
        with self.assertNumQueries(3):
            rows = latest_activities(user, now)
        self.assertCountEqual(
            rows,
            [
                {"child_id": first.pk, "kind": "changes", "at": now.isoformat()},
                {"child_id": second.pk, "kind": "changes", "at": old.isoformat()},
            ],
        )
        self.assertEqual(latest_activities(user, now, second.pk), [rows[1]])
