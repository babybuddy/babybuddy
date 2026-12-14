# -*- coding: utf-8 -*-
import importlib
import os
import shutil
import tempfile
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.test import Client as HttpClient
from django.test import RequestFactory
from django.test import override_settings
from django.urls import clear_url_caches, resolve, set_script_prefix

from faker import Faker

from babybuddy import urls as babybuddy_urls
from babybuddy.views import AuthenticatedMediaView

# Minimal content used for the tests; the media view derives the content type
# from the file extension, so the bytes do not need to form a valid image.
TEST_FILE_CONTENT = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01"
# A DIFFERENT set of bytes with the SAME length as TEST_FILE_CONTENT, used to
# prove the ETag changes when a same-size file is replaced within one second.
REPLACEMENT_CONTENT = b"\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b\x0c"


@override_settings(DEBUG=False)
class AuthenticatedMediaTestCase(TestCase):
    """
    Tests for authenticated media serving, which is unconditional: the media
    route is ALWAYS registered (see urls.py) and serves files only to
    logged-in users. ``DEBUG`` is pinned to ``False`` for a deterministic
    suite independent of a local ``.env``; the route is registered whatever
    DEBUG is, so media is never served without authentication.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        call_command("migrate", verbosity=0)

        cls.c = HttpClient()

        fake = Faker()
        fake_user = fake.simple_profile()
        cls.credentials = {
            "username": fake_user["username"],
            "password": fake.password(),
        }
        cls.user = get_user_model().objects.create_user(**cls.credentials)

    def setUp(self):
        self.test_dir = os.path.join(settings.MEDIA_ROOT, uuid.uuid4().hex)
        os.makedirs(self.test_dir, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.test_dir, ignore_errors=True)
        self.jpeg_path = os.path.join(self.test_dir, "photo.jpg")
        with open(self.jpeg_path, "wb") as image_file:
            image_file.write(TEST_FILE_CONTENT)
        self.media_url = "/media/" + os.path.relpath(
            self.jpeg_path, settings.MEDIA_ROOT
        )

    def test_route_registered(self):
        # The authenticated media route is registered unconditionally: there
        # is no setting to turn it on or off.
        match = resolve(self.media_url)
        self.assertEqual(match.func.view_class, AuthenticatedMediaView)

    def test_subdirectory_install_route_is_prefix_free(self):
        # In a subdirectory install the web server strips the mount prefix from
        # PATH_INFO, and Django prepends the script prefix to MEDIA_URL on
        # access. The media route must still be the prefix-free
        # "media/<path:path>" so that it matches the request path; otherwise
        # every image 404s in that (supported) deployment mode.
        self.addCleanup(set_script_prefix, "/")
        set_script_prefix("/babybuddy/")
        with override_settings(DEBUG=False, MEDIA_URL="/babybuddy/media/"):
            importlib.reload(babybuddy_urls)
            clear_url_caches()
            match = resolve("/media/CACHE/images/x.jpg")
            self.assertEqual(match.func.view_class, AuthenticatedMediaView)
        # The override is now off; reload to restore the default URL state.
        importlib.reload(babybuddy_urls)
        clear_url_caches()

    def test_anonymous_user_redirected_to_login(self):
        response = self.c.get(self.media_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_authenticated_user_gets_file(self):
        self.c.login(**self.credentials)
        response = self.c.get(self.media_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/jpeg")
        self.assertIn("ETag", response)
        self.assertIn("Last-Modified", response)
        self.assertEqual(int(response["Content-Length"]), len(TEST_FILE_CONTENT))
        self.assertEqual(b"".join(response.streaming_content), TEST_FILE_CONTENT)

    def test_cache_control_is_private_no_cache(self):
        # Media must not be stored by shared caches, but a browser may store
        # and revalidate it; it must NOT be marked no-store (which would make
        # the conditional-request support unreachable). Pin the exact directive
        # form: a boolean-valued directive such as "private=False" is not
        # equivalent and must not pass.
        self.c.login(**self.credentials)
        response = self.c.get(self.media_url)
        self.assertEqual(response["Cache-Control"], "private, no-cache")

    def test_head_request(self):
        self.c.login(**self.credentials)
        response = self.c.head(self.media_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/jpeg")
        self.assertIn("ETag", response)
        self.assertIn("Last-Modified", response)

    def test_missing_file_returns_404(self):
        self.c.login(**self.credentials)
        response = self.c.get("/media/no-such-file.jpg")
        self.assertEqual(response.status_code, 404)

    def test_directory_returns_404(self):
        self.c.login(**self.credentials)
        response = self.c.get("/media/" + os.path.basename(self.test_dir) + "/")
        self.assertEqual(response.status_code, 404)

    def test_path_traversal_rejected(self):
        self.c.login(**self.credentials)
        # Target a file that EXISTS outside MEDIA_ROOT (the repo-root
        # manage.py): a naive os.path.join would serve it (200 + contents),
        # but safe_join must reject the traversal (404). This pins the
        # security control itself, not just the missing-file fallback.
        response = self.c.get("/media/../manage.py")
        self.assertEqual(response.status_code, 404)

    def test_unknown_extension_returns_octet_stream(self):
        # An extension mimetypes does not map falls back to the default
        # content type rather than serving a wrong/missing one.
        self.c.login(**self.credentials)
        unknown_path = os.path.join(self.test_dir, "photo.unknownext")
        with open(unknown_path, "wb") as unknown_file:
            unknown_file.write(TEST_FILE_CONTENT)
        url = "/media/" + os.path.relpath(unknown_path, settings.MEDIA_ROOT)
        response = self.c.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/octet-stream")

    def test_if_none_match_returns_304(self):
        self.c.login(**self.credentials)
        response = self.c.get(self.media_url)
        etag = response["ETag"]
        response = self.c.get(self.media_url, headers={"If-None-Match": etag})
        self.assertEqual(response.status_code, 304)
        # A 304 must carry the validators it replaces (RFC 9110 Section 15.4.5).
        self.assertIn("ETag", response)

    def test_if_none_match_multiple_tokens_returns_304(self):
        self.c.login(**self.credentials)
        response = self.c.get(self.media_url)
        etag = response["ETag"]
        header = f'{etag}, "decoy-0-0"'
        response = self.c.get(self.media_url, headers={"If-None-Match": header})
        self.assertEqual(response.status_code, 304)

    def test_if_none_match_mismatched_returns_200(self):
        # A non-matching If-None-Match must yield the full response. Pair it
        # with an If-Modified-Since that WOULD match, to pin the RFC 9110
        # Section 13.2.2 precedence: If-Modified-Since is only evaluated when
        # If-None-Match is absent, so this must NOT be a 304.
        self.c.login(**self.credentials)
        response = self.c.get(self.media_url)
        last_modified = response["Last-Modified"]
        response = self.c.get(
            self.media_url,
            headers={
                "If-None-Match": '"stale-0-0"',
                "If-Modified-Since": last_modified,
            },
        )
        self.assertEqual(response.status_code, 200)

    def test_etag_changes_within_same_second(self):
        # Stale-image case: a same-size replacement within one second must
        # still change the ETag. os.utime(ns=...) keeps it deterministic.
        self.c.login(**self.credentials)

        os.utime(self.jpeg_path, ns=(1_700_000_000_100_000_000,) * 2)
        first = self.c.get(self.media_url)
        first_etag = first["ETag"]
        first_last_modified = first["Last-Modified"]
        self.assertEqual(b"".join(first.streaming_content), TEST_FILE_CONTENT)

        # Writing updates mtime, so set the nanosecond mtime AFTER writing.
        with open(self.jpeg_path, "wb") as image_file:
            image_file.write(REPLACEMENT_CONTENT)
        os.utime(self.jpeg_path, ns=(1_700_000_000_700_000_000,) * 2)
        second = self.c.get(self.media_url)

        self.assertNotEqual(second["ETag"], first_etag)
        self.assertEqual(second["Last-Modified"], first_last_modified)
        self.assertEqual(second["Content-Length"], first["Content-Length"])

        # The OLD ETag must not match: a full 200 with the new bytes, not 304.
        conditional = self.c.get(self.media_url, headers={"If-None-Match": first_etag})
        self.assertEqual(conditional.status_code, 200)
        self.assertEqual(conditional["Content-Length"], first["Content-Length"])
        self.assertEqual(b"".join(conditional.streaming_content), REPLACEMENT_CONTENT)

    def test_if_modified_since_returns_304(self):
        self.c.login(**self.credentials)
        response = self.c.get(self.media_url)
        last_modified = response["Last-Modified"]
        response = self.c.get(
            self.media_url, headers={"If-Modified-Since": last_modified}
        )
        self.assertEqual(response.status_code, 304)

    def test_stale_if_modified_since_returns_200(self):
        self.c.login(**self.credentials)
        response = self.c.get(
            self.media_url,
            headers={"If-Modified-Since": "Mon, 01 Jan 1900 00:00:00 GMT"},
        )
        self.assertEqual(response.status_code, 200)

    def test_malformed_if_modified_since_returns_200(self):
        # An invalid conditional header is ignored, not fatal.
        self.c.login(**self.credentials)
        response = self.c.get(
            self.media_url, headers={"If-Modified-Since": "not-a-date"}
        )
        self.assertEqual(response.status_code, 200)

    def test_anonymous_with_if_none_match_redirected_to_login(self):
        # The login check runs before any conditional handling, so an
        # anonymous request carrying a matching validator gets the login
        # redirect, never a 304 that would leak content metadata.
        response = self.c.get(self.media_url, headers={"If-None-Match": '"1-1"'})
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_authenticated_route_wins_over_debug(self):
        # D2: with DEBUG=True the media route must STILL resolve to the
        # authenticated view — there is no debug static serving of media, so
        # a stray DEBUG=True can never expose media without authentication.
        with override_settings(DEBUG=True):
            importlib.reload(babybuddy_urls)
            clear_url_caches()
            self.addCleanup(importlib.reload, babybuddy_urls)
            self.addCleanup(clear_url_caches)
            match = resolve(self.media_url)
            self.assertEqual(match.func.view_class, AuthenticatedMediaView)

    def test_head_returns_metadata_without_body(self):
        # D4: HEAD returns the metadata headers with an EMPTY body (RFC 9110),
        # checked below the test client, which strips HEAD bodies itself.
        self.c.login(**self.credentials)
        rel_path = os.path.relpath(self.jpeg_path, settings.MEDIA_ROOT)
        request = RequestFactory().head(f"/media/{rel_path}")
        request.user = self.user
        response = AuthenticatedMediaView.as_view()(request, path=rel_path)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"")
        self.assertEqual(
            int(response["Content-Length"]), os.path.getsize(self.jpeg_path)
        )
        self.assertIn("ETag", response)
        self.assertIn("Last-Modified", response)

    def test_symlink_outside_media_root_rejected(self):
        # D1: a symlink under MEDIA_ROOT that resolves outside the (resolved)
        # media root is not served, even though its target exists.
        self.c.login(**self.credentials)
        outside_dir = tempfile.mkdtemp(dir=settings.BASE_DIR)
        self.addCleanup(shutil.rmtree, outside_dir, ignore_errors=True)
        outside_file = os.path.join(outside_dir, "secret.txt")
        with open(outside_file, "w") as secret_file:
            secret_file.write("top secret")
        link_path = os.path.join(self.test_dir, "link.txt")
        os.symlink(outside_file, link_path)
        response = self.c.get(
            "/media/" + os.path.relpath(link_path, settings.MEDIA_ROOT)
        )
        self.assertEqual(response.status_code, 404)

    def test_ingress_conditional_get_returns_304_not_500(self):
        # D3: the Home Assistant ingress middleware must not crash on a 304
        # (HttpResponseNotModified carries no Content-Type); it has to pass
        # the response through instead of raising KeyError -> 500.
        self.c.login(**self.credentials)
        response = self.c.get(self.media_url)
        etag = response["ETag"]
        response = self.c.get(
            self.media_url,
            headers={
                "X-Hass-Source": "core.ingress",
                "X-Ingress-Path": "/magic/sub/url",
                "If-None-Match": etag,
            },
        )
        self.assertEqual(response.status_code, 304)

    def test_ingress_raster_media_not_logged_as_error(self):
        # A raster image has no URLs to rewrite, so no diagnostic.
        self.c.login(**self.credentials)
        with self.assertNoLogs(level="ERROR"):
            response = self.c.get(
                self.media_url,
                headers={
                    "X-Hass-Source": "core.ingress",
                    "X-Ingress-Path": "/magic/sub/url",
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), TEST_FILE_CONTENT)

    def test_ingress_on_route_html_keeps_streaming_diagnostic(self):
        # HTML can carry URLs, so it is not exempt (raster-only).
        self.c.login(**self.credentials)
        html_path = os.path.join(self.test_dir, "page.html")
        with open(html_path, "wb") as html_file:
            html_file.write(b"<html></html>")
        html_url = "/media/" + os.path.relpath(html_path, settings.MEDIA_ROOT)
        with self.assertLogs(level="ERROR") as logs:
            response = self.c.get(
                html_url,
                headers={
                    "X-Hass-Source": "core.ingress",
                    "X-Ingress-Path": "/magic/sub/url",
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            any("StreamingHttpResponse is not" in message for message in logs.output),
            "On-route HTML must keep the streaming diagnostic",
        )

    def test_ingress_on_route_svg_keeps_streaming_diagnostic(self):
        # SVG is markup that can carry URLs, so it is not exempt.
        self.c.login(**self.credentials)
        svg_path = os.path.join(self.test_dir, "icon.svg")
        with open(svg_path, "wb") as svg_file:
            svg_file.write(b"<svg></svg>")
        svg_url = "/media/" + os.path.relpath(svg_path, settings.MEDIA_ROOT)
        with self.assertLogs(level="ERROR") as logs:
            response = self.c.get(
                svg_url,
                headers={
                    "X-Hass-Source": "core.ingress",
                    "X-Ingress-Path": "/magic/sub/url",
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            any("StreamingHttpResponse is not" in message for message in logs.output),
            "On-route SVG must keep the streaming diagnostic",
        )
