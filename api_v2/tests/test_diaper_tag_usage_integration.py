"""Real tag aggregation and the existing Ninja form/save contracts."""

import json
from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from core.models import Child, DiaperChange, Note, Tag
from dashboard.workspace.tag_usage import diaper_tag_counts


class DiaperTagUsageIntegrationTests(TestCase):
    def test_frequency_persistence_and_deletion(self):
        user = get_user_model().objects.create_superuser("diaper-tags", password="test")
        self.client.force_login(user)
        child = Child.objects.create(first_name="Test", birth_date=date(2026, 1, 1))
        tag = Tag.objects.create(name="Frequent")
        unused = Tag.objects.create(name="Unused")
        note = Note.objects.create(child=child, note="Not a diaper")
        note.tags.add(unused)
        change = DiaperChange.objects.create(
            child=child, time=timezone.now(), wet=True, solid=False
        )
        change.tags.add(tag)
        response = self.client.post(
            "/api/v2/workspace/resources/changes/",
            {
                "values": json.dumps(
                    {
                        "child": child.pk,
                        "time": timezone.now().isoformat(),
                        "wet": True,
                        "solid": False,
                        "tags": "Frequent",
                    }
                )
            },
        )
        self.assertEqual(response.status_code, 200, response.content)
        fields = self.client.get(
            f"/api/v2/workspace/forms/changes/?child_id={child.pk}"
        ).json()["fields"]
        tags = next(f["suggestions"] for f in fields if f["name"] == "tags")
        self.assertEqual(
            {t["name"]: t["usage_count"] for t in tags}, {"Frequent": 2, "Unused": 0}
        )
        change.delete()
        self.assertEqual(diaper_tag_counts(), {"Frequent": 1})
        self.client.logout()
        self.assertEqual(
            self.client.get("/api/v2/workspace/forms/changes/").status_code, 401
        )
