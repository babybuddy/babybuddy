"""Workspace units isolate database, authentication services and delivery."""

import json
from datetime import date, datetime, time, timezone, timedelta
from types import SimpleNamespace
from unittest.mock import Mock, MagicMock, patch
from django import forms
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.test import SimpleTestCase, RequestFactory
from ninja.errors import HttpError
from taggit.forms import TagField
from core import models
from core.widgets import TagsEditor
from dashboard.workspace import (
    catalog,
    resources,
    accounts,
    form_projection as projection,
)
from api_v2 import workspace as api

NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)


class CatalogTests(SimpleTestCase):
    def test_overview_is_the_first_navigation_group(self):
        self.assertEqual(catalog.GROUPS[0][0], "overview")

    @patch.object(catalog, "access_expired", return_value=False)
    def test_catalog_permissions_and_resolution(self, expired):
        user = Mock(is_active=True, is_staff=True)
        user.has_perm.return_value = True
        result = catalog.catalog(user)
        self.assertEqual(len(result), len(catalog.RESOURCES))
        self.assertTrue(all(row["can_change"] for row in result))
        self.assertEqual(catalog.resolve(user, "weight", "view").model, models.Weight)
        with self.assertRaises(ObjectDoesNotExist):
            catalog.resolve(user, "unknown", "view")
        user.has_perm.return_value = False
        user.is_staff = False
        self.assertEqual(catalog.catalog(user), [])
        with self.assertRaises(PermissionDenied):
            catalog.resolve(user, "weight", "view")
        expired.return_value = True
        with self.assertRaises(PermissionDenied):
            catalog.require_active(user)
        user.is_active = False
        with self.assertRaises(PermissionDenied):
            catalog.require_active(user)


class ProjectionTests(SimpleTestCase):
    def test_values_and_field_types(self):
        with self.settings(TIME_ZONE="UTC"):
            for value, expected in [
                (None, ""),
                (NOW, "2026-11-29T12:00:00"),
                (NOW.replace(tzinfo=None), "2026-11-29T12:00:00"),
                (date(2026, 1, 1), "2026-01-01"),
                (time(10), "10:00:00"),
                (models.Child(pk=7), "7"),
                (True, True),
                (["a", "b"], "a, b"),
                (12, "12"),
            ]:
                self.assertEqual(projection.value_data(value), expected)
        for field, expected in [
            (forms.FileField(), "file"),
            (forms.NullBooleanField(), "nullable-boolean"),
            (forms.BooleanField(), "checkbox"),
            (forms.ChoiceField(), "select"),
            (forms.DateTimeField(), "datetime-local"),
            (forms.DateField(), "date"),
            (forms.TimeField(), "time"),
            (forms.DecimalField(), "number"),
            (TagField(), "tags"),
            (forms.CharField(widget=forms.Textarea), "textarea"),
            (forms.CharField(), "text"),
            (forms.CharField(widget=forms.PasswordInput), "password"),
            (forms.CharField(widget=forms.TextInput(attrs={"type": "color"})), "color"),
        ]:
            self.assertEqual(projection.field_type(field), expected)

    @patch.object(models.Tag.objects, "order_by")
    def test_projection_options_hidden_tags_files_and_errors(self, tags):
        tags.return_value.values.return_value = []

        class Example(forms.Form):
            title = forms.CharField(
                help_text="<strong>Plain help</strong>", max_length=40
            )
            hidden = forms.CharField(widget=forms.HiddenInput)
            choice = forms.ChoiceField(choices=[("a", "A"), ("Group", [("b", "B")])])
            unknown = forms.NullBooleanField()
            count = forms.IntegerField()
            password = forms.CharField(
                widget=forms.PasswordInput, initial="never exposed"
            )
            file = forms.FileField()
            tags = TagField(widget=TagsEditor)

        form = Example(
            initial={
                "file": SimpleNamespace(url="/media/file.png"),
                "unknown": False,
                "tags": [SimpleNamespace(name="a,b"), SimpleNamespace(name="two")],
            }
        )
        fields = {field["name"]: field for field in projection.project_form(form)}
        self.assertNotIn("hidden", fields)
        self.assertEqual(fields["password"]["value"], "")
        self.assertEqual(fields["unknown"]["value"], "false")
        self.assertEqual(fields["file"]["file_url"], "/media/file.png")
        self.assertEqual(
            fields["choice"]["options"],
            [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
        )
        self.assertEqual(fields["count"]["step"], "1")
        self.assertEqual(fields["title"]["help"], "Plain help")
        self.assertIn('"a,b"', fields["tags"]["value"])
        self.assertEqual(
            next(
                field
                for field in projection.project_form(Example())
                if field["name"] == "unknown"
            )["value"],
            "",
        )
        self.assertIn("title", projection.form_errors(Example(data={})))


class ResourceTests(SimpleTestCase):
    def setUp(self):
        self.user = Mock()
        self.user.settings.pagination_count = 25
        self.resource = SimpleNamespace(
            kind="weight", model=Mock(), form=Mock(), timestamp="date", search=()
        )
        self.resource.model._meta.verbose_name = "Weight"
        self.instance = MagicMock(pk=3, date=date(2026, 11, 29), active=False)
        self.instance.__str__.return_value = "Record"
        self.resource.model.objects.get.return_value = self.instance
        self.resource.model.objects.select_for_update.return_value.get.return_value = (
            self.instance
        )
        self.resolve = patch.object(
            resources, "resolve", return_value=self.resource
        ).start()
        self.addCleanup(patch.stopall)

    def test_build_forms_preserves_user_child_bottle_and_timer_contracts(self):
        class FakeCoreForm(resources.forms.CoreModelForm):
            def __init__(self, **kwargs):
                self.kwargs = kwargs

        self.resource.form = FakeCoreForm
        form = resources.build_form(
            self.user,
            self.resource,
            values={"a": 1},
            files={"image": "file"},
            child_id=8,
        )
        self.assertEqual(form.kwargs["initial"], {"child": 8})
        self.assertEqual(form.kwargs["data"], {"a": 1})
        self.assertIs(form.kwargs["user"], self.user)
        with self.assertRaises(ValidationError):
            resources.build_form(self.user, self.resource, timer_id=1)
        self.resource.kind = "sleep"
        timer = Mock(child_id=2)
        timer.can_be_consumed_by.return_value = True
        self.user.has_perm.return_value = True
        with patch.object(models.Timer.objects, "get", return_value=timer):
            form = resources.build_form(self.user, self.resource, timer_id=7)
            self.assertEqual(form.kwargs["initial"], {"child": 2})
            self.assertEqual(form.kwargs["timer"], 7)
            timer.child_id = None
            self.assertEqual(
                resources.build_form(self.user, self.resource, timer_id=7).kwargs[
                    "initial"
                ],
                {},
            )
            timer.can_be_consumed_by.return_value = False
            with self.assertRaises(PermissionDenied):
                resources.build_form(self.user, self.resource, timer_id=7)
        self.resource.kind = "users"
        with patch.object(resources.account_forms, "UserAddForm", FakeCoreForm):
            self.assertIsInstance(
                resources.build_form(self.user, self.resource), FakeCoreForm
            )
        self.resource.kind = "feedings"
        with patch.object(resources.forms, "BottleFeedingForm", FakeCoreForm):
            self.assertIsInstance(
                resources.build_form(self.user, self.resource, bottle=True),
                FakeCoreForm,
            )
        self.resource.form = forms.Form
        self.resource.kind = "tags"
        with patch.object(resources, "issubclass", return_value=False, create=True):
            self.resource.form = Mock(return_value="form")
            self.assertEqual(resources.build_form(self.user, self.resource), "form")

    @patch.object(resources, "project_form", return_value=[{"name": "weight"}])
    @patch.object(resources, "build_form")
    @patch.object(resources, "allowed", return_value=True)
    def test_entry_projects_permissions_and_timer_state(self, allowed, build, project):
        self.instance.start = NOW.replace(microsecond=123456)
        self.resource.model._meta.fields = [
            SimpleNamespace(name="start", get_internal_type=lambda: "DateTimeField"),
            SimpleNamespace(name="label", get_internal_type=lambda: "CharField"),
        ]
        self.assertEqual(
            resources.entry(self.user, "weight", 3)["instants"],
            {"start": self.instance.start.isoformat()},
        )
        self.assertIsNone(resources.entry(self.user, "weight")["id"])
        self.assertTrue(resources.entry(self.user, "weight", 3)["can_delete"])
        self.instance.start = NOW
        result = resources.entry(self.user, "timers", 3)
        self.assertTrue(result["can_convert"])
        self.assertEqual(result["start_at"], NOW.isoformat())

    @patch.object(resources, "build_form")
    def test_save_validates_unknown_fields_form_errors_and_model_errors(self, build):
        form = build.return_value
        form.fields = {"weight": Mock()}
        form.save.return_value = SimpleNamespace(pk=9)
        form.is_valid.return_value = True
        save = resources.save_entry.__wrapped__
        self.assertEqual(
            save(self.user, "weight", {"weight": 4}), {"id": 9, "kind": "weight"}
        )
        self.assertEqual(save(self.user, "weight", {"weight": 4}, pk=3)["id"], 9)
        with self.assertRaises(resources.InvalidForm):
            save(self.user, "weight", {"unexpected": 4})
        form.is_valid.return_value = False
        form.errors = {"weight": ["Invalid"]}
        with self.assertRaises(resources.InvalidForm) as caught:
            save(self.user, "weight", {})
        self.assertEqual(caught.exception.errors, {"weight": ["Invalid"]})
        form.is_valid.return_value = True
        form.save.side_effect = ValidationError("Rejected")
        with self.assertRaises(resources.InvalidForm):
            save(self.user, "weight", {})

    def test_delete_confirmation_and_restart(self):
        with self.assertRaises(resources.InvalidForm):
            resources.delete_entry.__wrapped__(self.user, "children", 3, "other")
        self.instance.delete.assert_not_called()
        self.assertEqual(
            resources.delete_entry.__wrapped__(self.user, "weight", 3, "Record"),
            {"ok": True},
        )
        self.instance.delete.assert_called_once()
        self.assertEqual(
            resources.restart_timer.__wrapped__(self.user, 3),
            {"id": 3, "kind": "timers"},
        )
        self.instance.restart.assert_called_once()

    def test_search_filters_and_ordering(self):
        query = MagicMock()
        query.filter.return_value = query
        self.resource.model.objects.all.return_value = query
        self.resource.model._meta.fields = [
            SimpleNamespace(name=name) for name in ["notes", "child"]
        ]
        resources.filtered_query(self.resource, 2, "baby")
        query.filter.assert_any_call(child_id=2)
        query.order_by.assert_called_with("-date", "-pk")
        resources.filtered_query(self.resource, search="12")
        self.resource.model._meta.fields = []
        resources.filtered_query(self.resource, search="absent")
        query.none.assert_called_once()
        self.resource.search = ("name",)
        resources.filtered_query(self.resource, search="name")

    @patch.object(resources, "record_data", return_value={})
    @patch.object(resources, "allowed", return_value=True)
    def test_rows_and_paginated_listing(self, allowed, record):
        self.instance.measured_time = None
        self.instance.child = None
        self.assertEqual(
            resources.row_data(self.user, self.resource, self.instance)["at"],
            "2026-11-29",
        )
        self.instance.measured_time = time(8, 15)
        self.assertEqual(
            resources.row_data(self.user, self.resource, self.instance)["at"],
            "2026-11-29T08:15:00",
        )
        self.instance.measured_time = None
        self.resource.kind = "users"
        self.instance.get_full_name.return_value = "Full"
        self.instance.email = "email@example.test"
        self.assertEqual(
            resources.row_data(self.user, self.resource, self.instance)["summary"],
            "Full · email@example.test",
        )
        self.instance.child = "Baby"
        query = MagicMock()
        query.count.return_value = 26
        query.__getitem__.return_value = [self.instance]
        with patch.object(resources, "filtered_query", return_value=query):
            result = resources.entries(self.user, "weight", 2, 1, "search")
        self.assertEqual(result["count"], 26)
        query.__getitem__.assert_called_with(slice(25, 50))

    @patch.object(resources, "require_active")
    @patch.object(resources, "allowed", return_value=True)
    @patch.object(resources, "record_data")
    @patch.object(resources, "filtered_query")
    def test_history_filters_permission_tags_and_pagination(
        self, query, record, allowed, active
    ):
        self.user.has_perm.return_value = True
        query.return_value.count.return_value = 1
        query.return_value.filter.return_value = query.return_value
        query.return_value.prefetch_related.return_value = [self.instance]
        record.return_value = {"at": NOW.isoformat(), "id": "weight:1"}
        result = resources.history(self.user, kind="weight", tag_id=1)
        self.assertEqual(len(result["records"]), 1)
        query.return_value.filter.assert_called_with(tags__pk=1)
        allowed.return_value = False
        self.assertEqual(resources.history(self.user, kind="weight")["count"], 0)
        allowed.return_value = True
        self.user.has_perm.side_effect = lambda key: key != "core.view_tag"
        with self.assertRaises(PermissionDenied):
            resources.history(self.user, kind="weight", tag_id=1)
        self.user.has_perm.side_effect = lambda key: False
        with self.assertRaises(PermissionDenied):
            resources.history(self.user)


class AccountTests(SimpleTestCase):
    def setUp(self):
        self.user = Mock(is_staff=True)
        self.active = patch.object(accounts, "require_active").start()
        self.addCleanup(patch.stopall)

    @patch.object(accounts.forms, "UserForm")
    @patch.object(accounts.forms, "UserSettingsForm")
    @patch.object(accounts, "PasswordChangeForm")
    @patch.object(accounts.settings_forms, "customized_editor")
    @patch.object(accounts.loading, "get_all_settings", return_value=[])
    def test_account_form_selection(
        self, settings, editor, password, preferences, user
    ):
        preferences.return_value.fields = {
            "dashboard_refresh_rate": forms.ChoiceField(
                choices=[(None, "Disabled"), (timedelta(minutes=1), "minute")]
            ),
            "dashboard_hide_age": forms.ChoiceField(
                choices=[(timedelta(days=2), "days"), (timedelta(weeks=1), "week")]
            ),
            "pagination_count": forms.ChoiceField(
                choices=[(0, "Show All"), (25, "Page")]
            ),
        }
        self.assertEqual(len(accounts.account_forms(self.user, "profile")), 2)
        accounts.account_forms(self.user, "password")
        password.assert_called_with(self.user, data=None)
        accounts.account_forms(self.user, "site")
        editor.assert_called_once_with(self.user, [])
        self.user.is_staff = False
        with self.assertRaises(PermissionDenied):
            accounts.account_forms(self.user, "site")
        with self.assertRaises(ObjectDoesNotExist):
            accounts.account_forms(self.user, "missing")

    @patch.object(accounts, "account_forms")
    @patch.object(accounts, "project_form", return_value=[{"name": "name"}])
    @patch.object(accounts.loading, "set_setting_value")
    def test_save_and_project_account_with_validation(
        self, setting, project, forms_mock
    ):
        form = Mock()
        forms_mock.return_value = [form]
        self.assertEqual(
            accounts.account_fields(self.user, "profile"),
            {"fields": [{"name": "name"}]},
        )
        form.is_valid.return_value = False
        form.errors = {"name": ["invalid"]}
        with self.assertRaises(resources.InvalidForm):
            accounts.save_account.__wrapped__(self.user, "profile", {})
        form.save.assert_not_called()
        form.is_valid.return_value = True
        self.assertEqual(
            accounts.save_account.__wrapped__(self.user, "profile", {}), {"ok": True}
        )
        form.cleaned_data = {"dashboard__refresh_rate": "value"}
        with patch.object(accounts.settings_forms, "RE_FIELD_NAME") as pattern:
            pattern.fullmatch.return_value.groups.return_value = (
                "dashboard",
                "refresh_rate",
            )
            accounts.save_account.__wrapped__(self.user, "site", {})
        setting.assert_called_once_with("dashboard", "refresh_rate", "value")

    @patch.object(accounts, "resolve")
    @patch.object(accounts, "reset")
    def test_unlock(self, reset, resolve):
        resolve.return_value.model.objects.get.return_value.username = "target"
        self.assertEqual(accounts.unlock_user(self.user, 2), {"ok": True})
        reset.assert_called_once_with(username="target")

    @patch.object(accounts.Token.objects, "get_or_create")
    @patch.object(accounts.Token.objects, "filter")
    def test_credentials_are_explicit_and_regeneration_is_scoped(
        self, filtered, created
    ):
        created.return_value = (SimpleNamespace(key="unit-test-key"), False)
        result = accounts.api_credentials.__wrapped__(
            self.user, "https://test/", session_cookies={"ingress_session": "test"}
        )
        self.assertTrue(result["qr"].startswith("data:"))
        self.assertEqual(
            json.loads(result["device"].split(":", 1)[1])["api_key"], "unit-test-key"
        )
        filtered.assert_not_called()
        accounts.api_credentials.__wrapped__(
            self.user, "https://test/", regenerate=True
        )
        filtered.assert_called_once_with(user=self.user)
        filtered.return_value.delete.assert_called_once()

    @patch.object(accounts, "PasswordResetForm")
    @patch.object(accounts, "project_form", return_value=[])
    def test_reset_email_form(self, project, factory):
        self.assertEqual(accounts.reset_fields(), {"fields": []})
        form = factory.return_value
        form.is_valid.return_value = False
        form.errors = {"email": ["Invalid"]}
        with self.assertRaises(resources.InvalidForm):
            accounts.request_reset({}, "test", False)
        form.is_valid.return_value = True
        self.assertEqual(
            accounts.request_reset({"email": "user@test"}, "test", True), {"ok": True}
        )
        form.save.assert_called_once_with(
            domain_override="test",
            use_https=True,
            email_template_name="babybuddy/workspace_password_reset_email.txt",
        )

    @patch.object(accounts, "get_user_model")
    @patch.object(accounts.default_token_generator, "check_token", return_value=True)
    def test_reset_token_checks_and_invalid_encoding(self, check, model):
        model.return_value.DoesNotExist = ObjectDoesNotExist
        model.return_value.objects.get.return_value = SimpleNamespace(is_active=True)
        self.assertTrue(accounts.reset_user("MQ", "token").is_active)
        check.return_value = False
        with self.assertRaises(ObjectDoesNotExist):
            accounts.reset_user("MQ", "token")
        check.return_value = True
        model.return_value.objects.get.return_value.is_active = False
        with self.assertRaises(ObjectDoesNotExist):
            accounts.reset_user("MQ", "token")
        model.return_value.objects.get.side_effect = ObjectDoesNotExist
        with self.assertRaises(ObjectDoesNotExist):
            accounts.reset_user("MQ", "token")

    @patch.object(accounts, "reset_user")
    @patch.object(accounts, "SetPasswordForm")
    @patch.object(accounts, "project_form", return_value=[])
    def test_reset_password_validates_before_saving(self, project, factory, user):
        self.assertEqual(accounts.reset_password("uid", "token"), {"fields": []})
        form = factory.return_value
        form.is_valid.return_value = False
        form.errors = {"new_password2": ["Mismatch"]}
        with self.assertRaises(resources.InvalidForm):
            accounts.reset_password("uid", "token", {})
        form.is_valid.return_value = True
        self.assertEqual(accounts.reset_password("uid", "token", {}), {"ok": True})
        form.save.assert_called_once()


class TransportTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().get("/")
        self.request.user = Mock(is_staff=True)

    def test_error_translation(self):
        for error, status in [(PermissionDenied(), 403), (ObjectDoesNotExist(), 404)]:
            with self.assertRaises(HttpError) as caught:
                api.errors(Mock(side_effect=error))()
            self.assertEqual(caught.exception.status_code, status)
        for error in [
            resources.InvalidForm({"name": ["Invalid"]}),
            ValidationError("Invalid"),
            ValidationError({"name": ["Invalid"]}),
        ]:
            result = api.errors(Mock(side_effect=error))()
            self.assertEqual(result.status_code, 422)
            self.assertIn("errors", json.loads(result.content))
        self.assertEqual(api.errors(lambda: "value")(), "value")

    @patch(
        "custom_activities.services.capabilities",
        return_value={"definitions": {"view": True}},
    )
    @patch.object(api, "catalog")
    @patch.object(api, "resources")
    @patch.object(api, "accounts")
    def test_authenticated_handlers_delegate_explicit_contracts(
        self, accounts_mock, resource_mock, catalog_mock, capabilities_mock
    ):
        resource_mock.InvalidForm = resources.InvalidForm
        catalog_mock.GROUPS = [("overview", "Overview")]
        catalog_mock.catalog.return_value = []
        result = api.workspace(self.request)
        self.assertTrue(result["can_administer"])
        self.assertTrue(result["can_custom_activities"])
        self.assertTrue(result["can_milestones"])
        capabilities_mock.assert_called_once_with(self.request.user)
        api.history(self.request, 2, 1, "search", "weight", 3)
        resource_mock.history.assert_called_once_with(
            self.request.user, 2, 1, "search", "weight", 3
        )
        api.entries(self.request, "weight", 2, 1, "search")
        api.new_entry(self.request, "sleep", 1, 2, False)
        with patch(
            "dashboard.offline_revisions.entry_with_revision",
            return_value={"revision": "current"},
        ) as revised:
            self.assertEqual(
                api.entry(self.request, "weight", 1), {"revision": "current"}
            )
            revised.assert_called_once_with(self.request.user, "weight", 1)
        payload = SimpleNamespace(
            values={"weight": 4}, timer_id=2, bottle=True, remove_attachments=[]
        )
        api.create(self.request, "weight", payload, picture="file")
        resource_mock.save_entry.assert_called_with(
            self.request.user,
            "weight",
            payload.values,
            files={"picture": "file"},
            timer_id=2,
            bottle=True,
            uploads=None,
            remove_attachments=[],
        )
        api.update(self.request, "weight", 1, payload, image="image")
        api.delete(
            self.request, "weight", 1, api.ConfirmationInput(confirmation="Record")
        )
        api.restart(self.request, 1)
        api.unlock(self.request, 1)
        api.account(self.request, "profile")
        api.save_account(self.request, "profile", api.ValuesInput(values={}))
        with patch.object(api, "update_session_auth_hash") as update:
            api.save_account(self.request, "password", api.ValuesInput(values={}))
            update.assert_called_once_with(self.request, self.request.user)
        for call in [
            lambda: api.history(self.request, page=0),
            lambda: api.entries(self.request, "weight", page=0),
        ]:
            with self.assertRaises(HttpError):
                call()

    @patch.object(api, "accounts")
    def test_sensitive_credentials_and_public_reset_contracts(self, service):
        service.api_credentials.return_value = {
            "key": "unit-key",
            "device": "device",
            "qr": "data:",
        }
        self.assertEqual(api.credentials(self.request)["Cache-Control"], "no-store")
        self.request.is_homeassistant_ingress_request = True
        self.request.COOKIES["ingress_session"] = "cookie"
        api.credentials(self.request, True)
        self.assertEqual(
            service.api_credentials.call_args.args[-1], {"ingress_session": "cookie"}
        )
        api.reset_fields(self.request)
        api.reset_form(self.request, "uid", "token")
        api.request_reset.__wrapped__(self.request, api.ValuesInput(values={}))
        service.request_reset.assert_called_once_with({}, "testserver", False)
        api.confirm_reset.__wrapped__(
            self.request, api.PasswordResetInput(values={}, uid="uid", token="token")
        )
        service.reset_password.assert_called_with("uid", "token", {})


class TranslationTests(SimpleTestCase):
    def test_workspace_catalog_uses_active_language(self):
        from django.utils.translation import override
        from dashboard.workspace.i18n import messages

        with override("pt-BR"):
            self.assertEqual(messages()["Measurements"], "Medidas")
