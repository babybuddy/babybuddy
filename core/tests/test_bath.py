from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from core.models import Bath, Child, Tag


class BathTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_superuser("bath-admin")
        cls.child = Child.objects.create(
            first_name="Baby", last_name="One", birth_date=timezone.localdate()
        )
        cls.other_child = Child.objects.create(
            first_name="Baby", last_name="Two", birth_date=timezone.localdate()
        )
        cls.tag = Tag.objects.create(name="Evening")
        cls.second_tag = Tag.objects.create(name="Routine")

    def setUp(self):
        self.client.force_login(self.user)
        self.endpoint = reverse("api:bath-list")

    def test_api_crud_and_filters(self):
        time = timezone.now() - timedelta(days=1)
        recent = self.client.post(
            self.endpoint,
            {
                "child": self.child.pk,
                "time": time.isoformat(),
                "notes": "With bubbles",
                "tags": [self.tag.name, self.second_tag.name],
            },
            format="json",
        )
        self.assertEqual(recent.status_code, 201, recent.data)
        older = Bath.objects.create(child=self.child, time=time - timedelta(days=3))
        Bath.objects.create(child=self.other_child)
        items = self.client.get(self.endpoint, {"child": self.child.pk}).data["results"]
        self.assertEqual([item["id"] for item in items], [recent.data["id"], older.pk])

        response = self.client.get(
            self.endpoint,
            {
                "date_min": time.isoformat(),
                "tags": f"{self.tag.name},{self.second_tag.name}",
            },
        )
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0], recent.data)

        detail = reverse("api:bath-detail", args=[recent.data["id"]])
        self.assertEqual(self.client.get(detail).data, recent.data)
        patched = self.client.patch(detail, {"notes": "Updated"}, format="json")
        self.assertEqual(patched.data["notes"], "Updated")
        self.assertCountEqual(
            patched.data["tags"], [self.tag.name, self.second_tag.name]
        )
        put = self.client.put(
            detail,
            {"child": self.child.pk, "time": time.isoformat(), "tags": []},
            format="json",
        )
        self.assertEqual(put.status_code, 200, put.data)
        self.assertEqual(put.data["tags"], [])
        self.assertEqual(self.client.delete(detail).status_code, 204)
        self.assertEqual(self.client.get(detail).status_code, 404)

    def test_time_defaults_to_now_and_future_time_is_rejected(self):
        before = timezone.now()
        response = self.client.post(
            self.endpoint, {"child": self.child.pk}, format="json"
        )
        self.assertEqual(response.status_code, 201, response.data)
        bath = Bath.objects.get(pk=response.data["id"])
        self.assertLessEqual(before, bath.time)
        self.assertLessEqual(bath.time, timezone.now())
        self.assertIsNone(bath.notes)
        self.assertEqual(response.data["tags"], [])

        response = self.client.post(
            self.endpoint,
            {"child": self.child.pk, "time": (before + timedelta(days=1)).isoformat()},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("time", response.data)

    def test_add_from_dashboard_and_manage_bath_history(self):
        url = reverse("dashboard:dashboard-child", args=[self.child.slug])
        page = self.client.get(url)
        self.assertContains(page, "Last Bath")
        add_url = reverse("core:bath-add")
        self.assertContains(page, f"{add_url}?child={self.child.slug}")
        form = self.client.get(add_url, {"child": self.child.slug}).context["form"]
        self.assertEqual(form["child"].value(), self.child.pk)
        time = timezone.localtime() - timedelta(minutes=10)
        data = {
            "child": self.child.pk,
            "time": time.strftime("%Y-%m-%dT%H:%M"),
            "notes": "First bath",
            "tags": self.tag.name,
        }
        self.assertEqual(self.client.post(add_url, data).status_code, 302)
        bath = Bath.objects.get(child=self.child)
        self.assertEqual(list(bath.tags.names()), [self.tag.name])
        self.assertContains(self.client.get(url), "First bath")
        self.assertNotContains(
            self.client.get(
                reverse("dashboard:dashboard-child", args=[self.other_child.slug])
            ),
            "First bath",
        )

        page = self.client.get(
            reverse("core:timeline"), {"date": time.date().isoformat()}
        )
        self.assertContains(page, "Baby had a bath.")
        self.assertContains(page, "First bath")
        update_url = reverse("core:bath-update", args=[bath.pk])
        self.assertEqual(
            self.client.post(update_url, {**data, "notes": "Edited bath"}).status_code,
            302,
        )
        history = self.client.get(reverse("core:bath-list"), {"child": self.child.pk})
        self.assertContains(history, "Edited bath")
        self.assertEqual(
            self.client.post(reverse("core:bath-delete", args=[bath.pk])).status_code,
            302,
        )
        self.assertFalse(Bath.objects.exists())

    def test_roles_and_ui_permissions(self):
        bath = Bath.objects.create(child=self.child, notes="Private bath notes")
        detail = reverse("api:bath-detail", args=[bath.pk])
        url = reverse("dashboard:dashboard-child", args=[self.child.slug])
        user = get_user_model().objects.create_user("bath-viewer")
        user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="core", codename="view_child"
            )
        )
        self.client.force_login(user)
        self.assertEqual(self.client.get(detail).status_code, 403)
        self.assertEqual(self.client.head(detail).status_code, 403)
        self.assertNotContains(self.client.get(url), "Last Bath")
        self.assertNotContains(
            self.client.get(reverse("core:timeline")), "Private bath notes"
        )

        user.groups.add(
            Group.objects.get(name=settings.BABY_BUDDY["READ_ONLY_GROUP_NAME"])
        )
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertEqual(
            self.client.put(detail, {"child": self.child.pk}).status_code, 403
        )
        self.assertEqual(
            self.client.post(self.endpoint, {"child": self.child.pk}).status_code, 403
        )
        self.assertContains(self.client.get(url), "Last Bath")
        self.assertNotContains(self.client.get(url), reverse("core:bath-add"))

        user.groups.set(
            [Group.objects.get(name=settings.BABY_BUDDY["CAREGIVER_GROUP_NAME"])]
        )
        self.assertEqual(
            self.client.post(self.endpoint, {"child": self.child.pk}).status_code, 201
        )
        self.assertEqual(
            self.client.patch(
                detail, {"tags": [self.tag.name]}, format="json"
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.patch(detail, {"notes": "Caregiver"}).status_code, 200
        )
        self.assertEqual(self.client.delete(detail).status_code, 403)
