import json
from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase, Client
from django.utils import timezone
from core import models


class WorkspaceIntegrationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            "workspace-admin", password="test"
        )
        self.child = models.Child.objects.create(
            first_name="Baby", birth_date=date(2026, 1, 1)
        )
        self.client.force_login(self.user)
        self.base = "/api/v2/workspace/"

    def save(self, kind, values, pk=None, **extra):
        path = self.base + "resources/" + kind + "/" + (f"{pk}/" if pk else "")
        return self.client.post(path, {"values": json.dumps(values), **extra})

    def test_catalog_forms_and_crud_preserve_model_validation(self):
        response = self.client.get(self.base)
        self.assertEqual(response.status_code, 200)
        for kind in [
            "feedings",
            "changes",
            "sleep",
            "weight",
            "notes",
            "children",
            "timers",
            "tags",
            "users",
            "medication",
        ]:
            with self.subTest(kind=kind):
                response = self.client.get(self.base + f"forms/{kind}/")
                self.assertEqual(response.status_code, 200, response.content)
        invalid = self.save(
            "weight", {"child": self.child.pk, "date": "2999-01-01", "weight": 4}
        )
        self.assertEqual(invalid.status_code, 422, invalid.content)
        saved = self.save(
            "weight",
            {
                "child": self.child.pk,
                "date": "2026-11-28",
                "weight": 4,
                "notes": "Initial",
            },
        )
        self.assertEqual(saved.status_code, 200, saved.content)
        pk = saved.json()["id"]
        edited = self.save(
            "weight",
            {
                "child": self.child.pk,
                "date": "2026-11-28",
                "weight": 4.5,
                "notes": "Updated",
            },
            pk,
        )
        self.assertEqual(edited.status_code, 200, edited.content)
        record = models.Weight.objects.get(pk=pk)
        self.assertEqual(record.weight, 4.5)
        self.assertEqual(
            self.client.get(self.base + f"resources/weight/{pk}/").status_code, 200
        )
        self.assertEqual(
            self.client.get(self.base + "history/?search=Updated").json()["count"], 1
        )
        url = self.base + f"resources/weight/{pk}/delete/"
        self.assertEqual(
            self.client.post(
                self.base + f"resources/children/{self.child.pk}/delete/",
                {"confirmation": "wrong"},
                content_type="application/json",
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(url, {}, content_type="application/json").status_code,
            200,
        )
        self.assertFalse(models.Weight.objects.filter(pk=pk).exists())

    def test_diaper_groups_translations_and_bottle_field_order(self):
        self.user.settings.language = "pt-BR"
        self.user.settings.save()
        response = self.client.get(self.base + "forms/changes/")
        fields = {field["name"]: field for field in response.json()["fields"]}
        self.assertEqual(fields["wet"]["group"], "Conteúdo")
        self.assertEqual(fields["solid"]["group"], "Conteúdo")
        colors = {option["label"] for option in fields["color"]["options"]}
        self.assertTrue({"Cinza", "Laranja", "Vermelho", "Branco"}.issubset(colors))
        response = self.save(
            "changes",
            {
                "child": self.child.pk,
                "time": timezone.now().isoformat(),
                "wet": True,
                "solid": True,
            },
        )
        self.assertEqual(response.status_code, 200, response.content)
        change = models.DiaperChange.objects.get(pk=response.json()["id"])
        self.assertTrue(change.wet)
        self.assertTrue(change.solid)
        fields = self.client.get(self.base + "forms/feedings/?bottle=true").json()[
            "fields"
        ]
        self.assertEqual(
            [field["name"] for field in fields[:5]],
            ["child", "type", "start", "amount_unit", "amount"],
        )

    def test_timer_conversion_is_atomic_and_checks_owner(self):
        timer = models.Timer.objects.create(
            user=self.user,
            child=self.child,
            start=timezone.now() - timedelta(minutes=10),
        )
        values = {
            "child": self.child.pk,
            "start": timer.start.isoformat(),
            "end": timezone.now().isoformat(),
            "nap": True,
        }
        response = self.save("sleep", {**values, "end": "invalid"}, timer_id=timer.pk)
        self.assertEqual(response.status_code, 422, response.content)
        self.assertTrue(models.Timer.objects.filter(pk=timer.pk).exists())
        response = self.save("sleep", values, timer_id=timer.pk)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(models.Timer.objects.filter(pk=timer.pk).exists())
        self.assertEqual(models.Sleep.objects.count(), 1)

    def test_authorization_and_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.get(self.base).status_code, 401)
        client.force_login(self.user)
        self.assertEqual(
            client.post(self.base + "resources/weight/", {"values": "{}"}).status_code,
            403,
        )
        reader = get_user_model().objects.create_user("workspace-reader")
        reader.user_permissions.add(
            Permission.objects.get(codename="view_weight"),
            Permission.objects.get(codename="view_child"),
        )
        self.client.force_login(reader)
        self.assertEqual(self.save("weight", {}).status_code, 403)
        self.assertEqual(
            self.client.get(self.base + "resources/users/").status_code, 403
        )
        self.assertEqual(self.client.get(self.base + "account/site/").status_code, 403)
        self.assertEqual(self.client.get(self.base + "forms/weight/").status_code, 403)
        self.assertEqual(
            self.client.get(self.base + "resources/weight/").status_code, 200
        )
        self.assertEqual(
            self.client.get(self.base + "resources/unknown/").status_code, 404
        )
        self.assertEqual(
            self.client.get(self.base + "history/?page=0").status_code, 422
        )

    def test_account_preferences_and_site_fields(self):
        for section in ["profile", "password", "site"]:
            response = self.client.get(self.base + f"account/{section}/")
            self.assertEqual(response.status_code, 200, response.content)
        fields = self.client.get(self.base + "account/profile/").json()["fields"]
        values = {f["name"]: f["value"] for f in fields}
        values.update(
            language="pt-BR", timezone="America/Sao_Paulo", first_name="Updated"
        )
        response = self.client.post(
            self.base + "account/profile/",
            {"values": values},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Updated")
        self.assertEqual(self.user.settings.timezone, "America/Sao_Paulo")

    def test_all_resource_forms_round_trip_and_paginated_history(self):
        now = timezone.now() - timedelta(minutes=1)
        child = self.child.pk
        payloads = {
            "bmi": {"child": child, "date": "2026-11-28", "bmi": 16},
            "head-circumference": {
                "child": child,
                "date": "2026-11-28",
                "head_circumference": 40,
            },
            "height": {"child": child, "date": "2026-11-28", "height": 60},
            "temperature": {"child": child, "time": now.isoformat(), "temperature": 37},
            "changes": {
                "child": child,
                "time": now.isoformat(),
                "wet": True,
                "solid": False,
            },
            "feedings": {
                "child": child,
                "start": (now - timedelta(minutes=10)).isoformat(),
                "end": now.isoformat(),
                "type": "formula",
                "method": "bottle",
                "amount": 60,
            },
            "pumping": {
                "child": child,
                "start": (now - timedelta(minutes=10)).isoformat(),
                "end": now.isoformat(),
                "amount": 60,
            },
            "tummy-times": {
                "child": child,
                "start": (now - timedelta(minutes=10)).isoformat(),
                "end": now.isoformat(),
            },
            "notes": {"child": child, "time": now.isoformat(), "note": "A note"},
            "medication": {
                "child": child,
                "time": now.isoformat(),
                "name": "Test medicine",
                "dosage": 1,
                "dosage_unit": "ml",
            },
            "timers": {"child": child, "start": now.isoformat(), "name": "Timer"},
            "tags": {"name": "Tag", "color": "#abcdef"},
            "children": {
                "first_name": "Second",
                "last_name": "Child",
                "birth_date": "2026-01-02",
            },
        }
        for kind, values in payloads.items():
            with self.subTest(kind=kind):
                response = self.save(kind, values)
                self.assertEqual(response.status_code, 200, response.content)
                record = self.client.get(
                    self.base + f'resources/{kind}/{response.json()["id"]}/'
                )
                self.assertEqual(record.status_code, 200, record.content)
                listing = self.client.get(self.base + f"resources/{kind}/")
                self.assertEqual(listing.status_code, 200, listing.content)
        timer = models.Timer.objects.get(name="Timer")
        self.assertEqual(
            self.client.post(
                self.base + f"timers/{timer.pk}/restart/",
                {},
                content_type="application/json",
            ).status_code,
            200,
        )
        for index in range(30):
            models.Note.objects.create(
                child=self.child,
                time=now - timedelta(minutes=index),
                note=f"Page note {index}",
            )
        second = self.client.get(self.base + "history/?kind=notes&page=2")
        self.assertEqual(second.json()["count"], 31)
        self.assertEqual(len(second.json()["records"]), 6)

    def test_user_permissions_password_reset_and_credentials(self):
        from unittest.mock import patch
        from django.core import mail
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        values = {
            "username": "new-reader",
            "password1": "Unit-test-password-897",
            "password2": "Unit-test-password-897",
            "is_active": True,
            "is_read_only": True,
        }
        response = self.save("users", values)
        self.assertEqual(response.status_code, 200, response.content)
        target = get_user_model().objects.get(pk=response.json()["id"])
        self.assertFalse(target.is_superuser)
        with patch("dashboard.workspace.accounts.reset") as reset:
            response = self.client.post(
                self.base + f"users/{target.pk}/unlock/",
                {},
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200, response.content)
            reset.assert_called_once_with(username=target.username)
        credentials = self.client.post(
            self.base + "credentials/", {}, content_type="application/json"
        )
        self.assertEqual(credentials.status_code, 200, credentials.content)
        self.assertEqual(credentials["Cache-Control"], "no-store")
        replacement = self.client.post(
            self.base + "credentials/?regenerate=true",
            {},
            content_type="application/json",
        )
        self.assertNotEqual(credentials.json()["key"], replacement.json()["key"])
        self.user.email = "unit@example.test"
        self.user.save()
        self.client.logout()
        with self.settings(
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
        ):
            response = self.client.post(
                self.base + "password-reset/",
                {"values": {"email": self.user.email}},
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 200, response.content)
            self.assertIn("/#/reset/", mail.outbox[-1].body)
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        self.assertEqual(
            self.client.get(self.base + f"password-reset/{uid}/{token}/").status_code,
            200,
        )
        response = self.client.post(
            self.base + "password-reset/confirm/",
            {
                "uid": uid,
                "token": token,
                "values": {
                    "new_password1": "New-passphrase-892",
                    "new_password2": "New-passphrase-892",
                },
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(
            self.client.get(self.base + f"password-reset/{uid}/{token}/").status_code,
            404,
        )

    def test_site_settings_save_and_password_change_keep_session(self):
        fields = self.client.get(self.base + "account/site/").json()["fields"]
        values = {field["name"]: field["value"] for field in fields}
        response = self.client.post(
            self.base + "account/site/",
            {"values": values},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        response = self.client.post(
            self.base + "account/password/",
            {
                "values": {
                    "old_password": "test",
                    "new_password1": "Changed-Password-791",
                    "new_password2": "Changed-Password-791",
                }
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.client.get(self.base).status_code, 200)

    def test_tags_editor_is_projected_and_round_trips_quoted_names(self):
        fields = self.client.get(self.base + "forms/weight/").json()["fields"]
        self.assertIn("tags", [field["name"] for field in fields])
        saved = self.save(
            "weight",
            {
                "child": self.child.pk,
                "date": "2026-11-28",
                "weight": 4,
                "tags": '"first, tag", second',
            },
        )
        self.assertEqual(saved.status_code, 200, saved.content)
        record = models.Weight.objects.get(pk=saved.json()["id"])
        self.assertEqual(set(record.tags.names()), {"first, tag", "second"})
        detail = self.client.get(self.base + f"resources/weight/{record.pk}/").json()
        values = {
            field["name"]: field["value"]
            for field in detail["fields"]
            if not field["disabled"]
        }
        edited = self.save("weight", values, record.pk)
        self.assertEqual(edited.status_code, 200, edited.content)
        self.assertEqual(set(record.tags.names()), {"first, tag", "second"})

    def test_quick_timer_status_and_successful_conversion_preserve_classic_workflow(
        self,
    ):
        path = self.base + "timers/"
        started = self.client.post(path + "start/", {}, content_type="application/json")
        self.assertEqual(started.status_code, 200, started.content)
        timer = models.Timer.objects.get(pk=started.json()["id"])
        self.assertEqual(timer.child_id, self.child.pk)
        self.assertEqual(timer.user_id, self.user.pk)
        status = self.client.get(path + f"{timer.pk}/status/").json()
        self.assertEqual(status["owner"], self.user.username)
        self.assertTrue(status["can_convert"])
        form = self.client.get(self.base + f"forms/sleep/?timer_id={timer.pk}").json()
        values = {field["name"]: field["value"] for field in form["fields"]}
        invalid = self.save("sleep", {**values, "end": "invalid"}, timer_id=timer.pk)
        self.assertEqual(invalid.status_code, 422)
        self.assertTrue(models.Timer.objects.filter(pk=timer.pk).exists())
        saved = self.save("sleep", values, timer_id=timer.pk)
        self.assertEqual(saved.status_code, 200, saved.content)
        self.assertFalse(models.Timer.objects.filter(pk=timer.pk).exists())
        self.assertEqual(self.client.get(path + f"{timer.pk}/status/").status_code, 404)
        count = models.Timer.objects.count()
        self.assertEqual(
            self.client.post(
                path + "start/", {"child_id": 9999}, content_type="application/json"
            ).status_code,
            404,
        )
        self.assertEqual(models.Timer.objects.count(), count)

    def test_direct_choices_tags_and_advanced_fields_survive_projection_and_save(self):
        models.Tag.objects.create(name="Recent", color="#123456")
        response = self.client.get(
            self.base + f"forms/feedings/?child_id={self.child.pk}"
        )
        fields = {field["name"]: field for field in response.json()["fields"]}
        self.assertEqual(fields["child"]["type"], "child-choice")
        self.assertEqual(fields["child"]["value"], str(self.child.pk))
        self.assertEqual(fields["method"]["type"], "radio")
        self.assertEqual(fields["type"]["type"], "radio")
        self.assertTrue(fields["tags"]["advanced"])
        self.assertEqual(fields["tags"]["suggestions"][0]["name"], "Recent")
        tags = next(
            item
            for item in self.client.get(self.base).json()["resources"]
            if item["kind"] == "tags"
        )
        self.assertEqual(tags["group"], "tags")
        values = {name: field["value"] for name, field in fields.items()}
        values.update(method="left breast", type="breast milk", tags="Recent")
        # Select actual existing choice identifiers rather than UI labels.
        values["method"] = next(
            option["value"]
            for option in fields["method"]["options"]
            if option["value"] == "left breast"
        )
        values["type"] = next(
            option["value"] for option in fields["type"]["options"] if option["value"]
        )
        result = self.save("feedings", values)
        self.assertEqual(result.status_code, 200, result.content)
        row = self.client.get(self.base + "resources/feedings/").json()["rows"][0]
        self.assertTrue(row["details"])
        self.assertEqual(row["tags"], ["Recent"])
