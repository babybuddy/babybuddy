import hashlib
import tempfile
from unittest.mock import patch
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.files.storage import FileSystemStorage
from babybuddy import app_releases as services
from babybuddy.app_release_models import AppRelease


class ReleaseIntegrationTests(TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.override = self.settings(MEDIA_ROOT=self.directory.name + "/media")
        self.override.enable()
        self.addCleanup(self.override.disable)
        storage = patch.object(
            AppRelease._meta.get_field("file"),
            "storage",
            FileSystemStorage(location=self.directory.name + "/app-releases"),
        )
        storage.start()
        self.addCleanup(storage.stop)
        self.staff = get_user_model().objects.create_user(
            "publisher", password="test", is_staff=True
        )
        self.reader = get_user_model().objects.create_user("reader", password="test")
        self.metadata = dict(
            package_name=services.PACKAGE,
            version_code=38,
            version_name="3.2.0",
            certificate_sha256="a" * 64,
        )

    def upload(self):
        with patch.object(services, "inspect_apk", return_value=self.metadata):
            return self.client.post(
                "/api/v2/app-releases/",
                {"apk": SimpleUploadedFile("update.apk", b"apk"), "notes": "News"},
            )

    def test_lifecycle_and_permissions(self):
        self.assertEqual(self.client.get("/api/v2/app-releases/").status_code, 401)
        self.client.force_login(self.reader)
        self.assertEqual(self.upload().status_code, 403)
        self.client.force_login(self.staff)
        response = self.upload()
        self.assertEqual(response.status_code, 200, response.content)
        release = response.json()
        self.assertEqual(release["sha256"], hashlib.sha256(b"apk").hexdigest())
        self.assertEqual(self.upload().status_code, 422)
        url = release["download_url"]
        check = "/api/v2/app-updates/?version_code=37&certificate_sha256=" + "a" * 64
        self.assertIsNone(self.client.get(check).json()["release"])
        self.assertEqual(self.client.get(url).status_code, 404)
        status = f"/api/v2/app-releases/{release['id']}/status/"
        self.assertEqual(
            self.client.post(
                status, {"status": "published"}, content_type="application/json"
            ).status_code,
            200,
        )
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(check).json()["release"]["version_code"], 38)
        self.assertIsNone(self.client.get(check.replace("37", "38")).json()["release"])
        self.assertIsNone(
            self.client.get(check.replace("a" * 64, "b" * 64)).json()["release"]
        )
        response = self.client.get(url)
        self.assertEqual(b"".join(response.streaming_content), b"apk")
        response.close()
        self.assertEqual(
            self.client.post(
                status, {"status": "withdrawn"}, content_type="application/json"
            ).status_code,
            403,
        )
        self.client.force_login(self.staff)
        self.assertEqual(
            self.client.post(
                status, {"status": "withdrawn"}, content_type="application/json"
            ).status_code,
            200,
        )
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertIsNone(self.client.get(check).json()["release"])
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.staff)
        self.assertEqual(
            strict.post(
                status, {"status": "published"}, content_type="application/json"
            ).status_code,
            403,
        )
        self.assertEqual(
            strict.post(
                "/api/v2/app-releases/", {"apk": SimpleUploadedFile("x.apk", b"x")}
            ).status_code,
            403,
        )

    def test_key_change_keeps_update_discovery_separate(self):
        self.client.force_login(self.staff)
        for version, key in [(38, "a"), (40, "b"), (39, "c")]:
            self.metadata.update(version_code=version, certificate_sha256=key * 64)
            release = self.upload().json()
            response = self.client.post(
                f"/api/v2/app-releases/{release['id']}/status/",
                {"status": "published"},
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 422 if version == 39 else 200)

        self.client.force_login(self.reader)
        for installed, key, expected in [
            (37, "a", 38),
            (38, "a", None),
            (39, "b", 40),
            (40, "b", None),
            (37, "c", None),
        ]:
            result = self.client.get(
                "/api/v2/app-updates/",
                {"version_code": installed, "certificate_sha256": key * 64},
            ).json()["release"]
            self.assertEqual(result and result["version_code"], expected)

    def test_real_apk_roundtrip_when_fixture_is_available(self):
        import os

        path = os.environ.get("APK_TEST_PATH")
        if not path:
            self.skipTest("APK_TEST_PATH is required for the real APK contract")
        self.client.force_login(self.staff)
        with open(path, "rb") as apk:
            response = self.client.post(
                "/api/v2/app-releases/",
                {"apk": apk, "notes": "Synthetic release validation"},
            )
        self.assertEqual(response.status_code, 200, response.content)
        release = response.json()
        self.assertEqual(release["package_name"], services.PACKAGE)
        self.assertEqual(len(release["certificate_sha256"]), 64)
        response = self.client.post(
            f"/api/v2/app-releases/{release['id']}/status/",
            {"status": "published"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.client.force_login(self.reader)
        response = self.client.get(release["download_url"])
        digest = hashlib.sha256()
        size = 0
        for chunk in response.streaming_content:
            digest.update(chunk)
            size += len(chunk)
        response.close()
        self.assertEqual(digest.hexdigest(), release["sha256"])
        self.assertEqual(size, release["size"])
        self.assertEqual(AppRelease.objects.count(), 1)

    def test_anonymous_login_download_tracks_publication_and_withdrawal(self):
        url = "/api/v2/app-releases/latest/download/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertIsNone(self.client.get("/api/v2/session/").json()["android_version"])
        for code, status in [
            (5, "published"),
            (9, "draft"),
            (7, "published"),
            (10, "withdrawn"),
        ]:
            AppRelease.objects.create(
                **(self.metadata | {"version_code": code, "version_name": f"1.{code}"}),
                status=status,
                file=SimpleUploadedFile("app.apk", str(code).encode()),
                size=1,
                sha256="b" * 64,
            )
        self.assertEqual(
            self.client.get("/api/v2/session/").json()["android_version"], "1.7"
        )
        self.assertEqual(self.client.get("/api/v2/app-releases/").status_code, 401)
        row = AppRelease.objects.get(version_code=7)
        self.assertEqual(
            self.client.get(f"/api/v2/app-releases/{row.pk}/download/").status_code, 401
        )
        for code in [7, 5]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b"".join(response.streaming_content), str(code).encode())
            response.close()
            AppRelease.objects.filter(version_code=code).update(status="withdrawn")
        self.assertEqual(self.client.get(url).status_code, 404)
