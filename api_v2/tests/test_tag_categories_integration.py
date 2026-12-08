"""Database and HTTP contracts for category editing and existing tag links."""

import json
from datetime import date
from django.contrib.auth import get_user_model
from django.test import TestCase
from core.models import Tag, TagCategory, Note, Child


class TagCategoryIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "categories", password="test"
        )
        self.client.force_login(self.user)
        self.base = "/api/v2/workspace/"

    def save(self, kind, values, pk=None):
        suffix = f"{pk}/" if pk else ""
        return self.client.post(
            self.base + f"resources/{kind}/" + suffix, {"values": json.dumps(values)}
        )

    def test_category_crud_scope_and_tag_associations(self):
        response = self.save(
            "tag-categories", {"name": "Feeding", "form_types": "feeding,pumping"}
        )
        self.assertEqual(response.status_code, 200, response.content)
        category = TagCategory.objects.get(pk=response.json()["id"])
        self.assertEqual(category.form_types, ["feeding", "pumping"])
        response = self.save(
            "tags", {"name": "Bottle", "color": "#123456", "category": category.pk}
        )
        self.assertEqual(response.status_code, 200, response.content)
        tag = Tag.objects.get(pk=response.json()["id"])
        child = Child.objects.create(first_name="Baby", birth_date=date(2026, 1, 1))
        note = Note.objects.create(child=child, note="Existing")
        note.tags.add(tag)
        for kind, expected in (("feedings", True), ("changes", False)):
            fields = self.client.get(self.base + f"forms/{kind}/").json()["fields"]
            suggestions = next(f["suggestions"] for f in fields if f["name"] == "tags")
            self.assertEqual(any(t["name"] == "Bottle" for t in suggestions), expected)
        detail = self.client.get(self.base + f"resources/notes/{note.pk}/").json()
        self.assertIn(
            "Bottle", next(f["value"] for f in detail["fields"] if f["name"] == "tags")
        )
        response = self.save(
            "tag-categories", {"name": "General", "form_types": "*"}, category.pk
        )
        self.assertEqual(response.status_code, 200)
        response = self.client.post(
            self.base + f"resources/tag-categories/{category.pk}/delete/",
            data=json.dumps({"confirmation": ""}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        tag.refresh_from_db()
        self.assertIsNone(tag.category_id)
        self.assertTrue(note.tags.filter(pk=tag.pk).exists())

    def test_invalid_scopes_duplicates_and_permissions(self):
        TagCategory.objects.create(name="Health")
        for values in (
            {"name": "Health", "form_types": ""},
            {"name": "Other", "form_types": "invalid"},
        ):
            self.assertEqual(self.save("tag-categories", values).status_code, 422)
        user = get_user_model().objects.create_user("readonly")
        self.client.force_login(user)
        self.assertEqual(
            self.save(
                "tag-categories", {"name": "Hidden", "form_types": ""}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(self.base + "resources/tag-categories/").status_code, 403
        )
