"""Release services and transport units with isolated storage/ORM/parser."""

import hashlib
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import SimpleTestCase, RequestFactory
from babybuddy import app_releases as services
from babybuddy import app_release_models as models
from babybuddy.app_release_messages import messages
from api_v2 import app_releases as api


class ReleaseUnitTests(SimpleTestCase):
    def setUp(self):
        self.user = SimpleNamespace(is_active=True, is_staff=True, pk=1)
        self.metadata = dict(
            package_name=services.PACKAGE,
            version_code=38,
            version_name="3.2.0",
            certificate_sha256="a" * 64,
        )

    def test_admin(self):
        services.require_admin(self.user)
        for active, staff in [(False, True), (True, False)]:
            with self.assertRaises(PermissionDenied):
                services.require_admin(
                    SimpleNamespace(is_active=active, is_staff=staff)
                )

    @patch("androguard.core.apk.APK")
    def test_inspect(self, parser):
        apk = parser.return_value
        apk.get_package.return_value = services.PACKAGE
        apk.get_androidversion_code.return_value = "38"
        apk.get_androidversion_name.return_value = "3.2.0"
        apk.get_certificates_der_v3.return_value = [b"cert"]
        self.assertEqual(
            services.inspect_apk("x")["certificate_sha256"],
            hashlib.sha256(b"cert").hexdigest(),
        )
        apk.get_certificates_der_v3.return_value = []
        apk.get_certificates_der_v2.return_value = [b"cert"]
        self.assertEqual(services.inspect_apk("x")["version_code"], 38)
        for method, value in [
            ("get_package", "other"),
            ("get_androidversion_code", "0"),
            ("get_androidversion_name", ""),
            ("get_androidversion_name", "x" * 101),
            ("get_certificates_der_v2", []),
        ]:
            original = getattr(apk, method).return_value
            getattr(apk, method).return_value = value
            with self.assertRaises(ValidationError):
                services.inspect_apk("x")
            getattr(apk, method).return_value = original
        parser.side_effect = ValueError("broken")
        with self.assertRaises(ValidationError):
            services.inspect_apk("x")

    def upload_file(self):
        return SimpleNamespace(name="app.apk", size=3, chunks=lambda: iter([b"apk"]))

    @patch.object(services, "inspect_apk")
    @patch.object(services, "AppRelease")
    def test_upload(self, model, inspect):
        inspect.return_value = self.metadata
        model.objects.filter.return_value.exists.return_value = False
        result = services.upload(self.user, self.upload_file(), " news ")
        self.assertEqual(result, model.return_value)
        self.assertEqual(
            model.call_args.kwargs["sha256"], hashlib.sha256(b"apk").hexdigest()
        )
        self.assertEqual(model.call_args.kwargs["notes"], "news")
        model.return_value.save.side_effect = OSError()
        with self.assertRaises(OSError):
            services.upload(self.user, self.upload_file(), "")
        model.return_value.file.delete.assert_called_once_with(save=False)
        model.return_value.save.side_effect = services.IntegrityError()
        with self.assertRaises(ValidationError):
            services.upload(self.user, self.upload_file(), "")
        model.objects.filter.return_value.exists.return_value = True
        with self.assertRaises(ValidationError):
            services.upload(self.user, self.upload_file(), "")

    def test_upload_limits(self):
        for name, size in [
            ("x.txt", 3),
            ("x.apk", 0),
            ("x.apk", services.MAX_SIZE + 1),
        ]:
            file = self.upload_file()
            file.name = name
            file.size = size
            with self.assertRaises(ValidationError):
                services.upload(self.user, file, "")
        with self.assertRaises(ValidationError):
            services.upload(self.user, self.upload_file(), "x" * 10001)
        with patch.object(services, "MAX_SIZE", 2):
            file = self.upload_file()
            file.size = 1
            with self.assertRaises(ValidationError):
                services.upload(self.user, file, "")

    @patch.object(services.transaction, "atomic")
    @patch.object(services, "AppRelease")
    def test_status(self, model, atomic):
        release = SimpleNamespace(
            pk=1,
            version_code=38,
            certificate_sha256="a",
            status="draft",
            published_at=None,
            save=MagicMock(),
        )
        model.objects.select_for_update.return_value.get.return_value = release
        previous = model.objects.filter.return_value.exclude.return_value
        previous.first.return_value = None
        self.assertEqual(services.set_status(self.user, 1, "published"), release)
        self.assertIsNotNone(release.published_at)
        services.set_status(self.user, 1, "published")
        services.set_status(self.user, 1, "withdrawn")
        with self.assertRaises(ValidationError):
            services.set_status(self.user, 1, "draft")
        previous.first.return_value = SimpleNamespace(version_code=39)
        with self.assertRaises(ValidationError):
            services.set_status(self.user, 1, "published")
        previous.first.return_value = SimpleNamespace(version_code=37)
        services.set_status(self.user, 1, "published")

    @patch.object(services, "AppRelease")
    def test_latest(self, model):
        services.latest(37, "a")
        model.objects.filter.assert_called_once_with(
            status="published", version_code__gt=37, certificate_sha256="a"
        )

    def test_storage_and_messages(self):
        with self.settings(MEDIA_ROOT="/tmp/example/media"):
            self.assertEqual(
                models.release_storage().location, "/tmp/example/app-releases"
            )
        self.assertTrue(models.release_path(None, "x").endswith(".apk"))
        self.assertIn("App updates", messages())

    @patch.object(api, "services")
    @patch.object(api, "AppRelease")
    def test_api(self, model, service):
        request = RequestFactory().get("/")
        request.user = self.user
        row = SimpleNamespace(
            **{name: None for name in api.ReleaseOutput.model_fields}, pk=3
        )
        row.version_name = "3.2.0"
        row.file = MagicMock()
        row.file.open.return_value = BytesIO(b"apk")
        self.assertIn("/3/download/", api.serialize(row)["download_url"])
        service.latest.return_value = row
        self.assertEqual(api.check(request, 1, "a")["release"]["version_name"], "3.2.0")
        service.latest.return_value = None
        self.assertIsNone(api.check(request, 1, "a")["release"])
        model.objects.all.return_value = [row]
        self.assertEqual(len(api.index(request)["releases"]), 1)
        service.upload.return_value = row
        service.set_status.return_value = row
        request._dont_enforce_csrf_checks = True
        api.upload(request, self.upload_file(), "news")
        api.status(request, 3, api.StatusInput(status="published"))
        model.objects.get.return_value = row
        response = api.download(request, 3)
        self.assertEqual(b"".join(response.streaming_content), b"apk")
        response.close()
        row.file.open.side_effect = FileNotFoundError
        from django.http import Http404

        with self.assertRaises(Http404):
            api.download(request, 3)

    @patch.object(services, "AppRelease")
    def test_public_download_uses_latest_published_only(self, model):
        from django.http import Http404

        query = model.objects.filter.return_value.order_by.return_value
        query.first.return_value = None
        self.assertIsNone(services.latest_version())
        with self.assertRaises(Http404):
            api.latest_apk(None)
        model.objects.filter.assert_called_with(status="published")
        model.objects.filter.return_value.order_by.assert_called_with("-version_code")
        release = MagicMock(version_name="4.1")
        release.file.open.return_value = BytesIO(b"current")
        query.first.return_value = release
        self.assertEqual(services.latest_version(), "4.1")
        response = api.latest_apk(None)
        self.assertIn("babybuddy-4.1.apk", response["Content-Disposition"])
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(b"".join(response.streaming_content), b"current")
        response.close()
        release.file.open.side_effect = FileNotFoundError
        with self.assertRaises(Http404):
            api.latest_apk(None)
