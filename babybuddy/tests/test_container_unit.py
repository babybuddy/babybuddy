"""Release initialization contracts without database or filesystem writes."""

import os
import runpy
import sys
import types
import unittest
from unittest.mock import MagicMock, patch
from subprocess import CalledProcessError
from babybuddy import container


class ContainerTests(unittest.TestCase):
    def setUp(self):
        fixture = patch.object(container, "configure_nginx")
        fixture.start()
        self.addCleanup(fixture.stop)

    def test_initializes_before_starting_services(self):
        with (
            patch.object(container, "configure_environment"),
            patch.object(container, "initialize_permissions"),
            patch.object(container.subprocess, "run") as run,
            patch("babybuddy.container_processes.serve") as serve,
        ):
            container.main()
        self.assertEqual(
            [c.args[0][2] for c in run.call_args_list[1:]],
            ["migrate", "createcachetable", "collectstatic"],
        )
        self.assertEqual(
            [c.args[0][3:] for c in run.call_args_list[1:]],
            [["--noinput"], [], ["--noinput"]],
        )
        self.assertTrue(
            all(
                c.kwargs["check"] and c.args[0][0] == sys.executable
                for c in run.call_args_list[1:]
            )
        )
        serve.assert_called_once()

    def test_failed_migration_prevents_services(self):
        with (
            patch.object(container, "configure_environment"),
            patch.object(container, "initialize_permissions"),
            patch.object(
                container.subprocess,
                "run",
                side_effect=CalledProcessError(1, "migrate"),
            ),
            patch("babybuddy.container_processes.serve") as serve,
        ):
            with self.assertRaises(CalledProcessError):
                container.main()
            serve.assert_not_called()

    def test_existing_key_and_legacy_environment_are_preserved_or_normalized(self):
        config = MagicMock()
        config.__truediv__.return_value.read_text.return_value = "existing-key\n"
        with (
            patch.dict(
                os.environ,
                {
                    "DJANGO_SETTINGS_MODULE": "babybuddy.settings.base",
                    "TZ": "America/Sao_Paulo",
                },
                clear=True,
            ),
            patch.object(container.secrets, "token_urlsafe") as generate,
        ):
            container.configure_environment(config)
            self.assertEqual(os.environ["SECRET_KEY"], "existing-key")
            self.assertEqual(
                os.environ["DJANGO_SETTINGS_MODULE"], "babybuddy.settings.container"
            )
            self.assertEqual(os.environ["TIME_ZONE"], "America/Sao_Paulo")
            self.assertEqual(os.environ["ALLOWED_HOSTS"], "*")
            generate.assert_not_called()
        config.__truediv__.return_value.write_text.assert_not_called()

    def test_explicit_environment_key_does_not_overwrite_persistent_key(self):
        config = MagicMock()
        with patch.dict(
            os.environ,
            {
                "SECRET_KEY": "explicit",
                "TIME_ZONE": "UTC",
                "ALLOWED_HOSTS": "example.test",
            },
            clear=True,
        ):
            container.configure_environment(config)
            self.assertEqual(os.environ["SECRET_KEY"], "explicit")
            self.assertEqual(os.environ["ALLOWED_HOSTS"], "example.test")
        config.__truediv__.assert_not_called()

    def test_first_start_creates_private_key_without_django_shell(self):
        config = MagicMock()
        key = config.__truediv__.return_value
        key.read_text.side_effect = FileNotFoundError()
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(
                container.secrets, "token_urlsafe", return_value="generated"
            ) as random,
            patch.object(container.os, "open", return_value=5) as open_file,
            patch.object(container.os, "fdopen") as descriptor,
        ):
            container.configure_environment(config)
            self.assertEqual(os.environ["SECRET_KEY"], "generated")
            self.assertEqual(os.environ["TIME_ZONE"], "UTC")
            random.assert_called_once_with(64)
            open_file.assert_called_once_with(
                key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
            )
            descriptor.return_value.__enter__.return_value.write.assert_called_once_with(
                "generated"
            )

    def test_invalid_persistent_key_is_not_rotated(self):
        for value in ("", "first\nsecond", "first\rsecond"):
            config = MagicMock()
            config.__truediv__.return_value.read_text.return_value = value
            with (
                patch.dict(os.environ, {}, clear=True),
                patch.object(container.secrets, "token_urlsafe") as generate,
            ):
                with self.assertRaisesRegex(ValueError, "malformed"):
                    container.configure_environment(config)
                generate.assert_not_called()

    def test_permissions_follow_puid_pgid_and_drop_root(self):
        config = MagicMock()
        with (
            patch.dict(os.environ, {"PUID": "1234", "PGID": "2345"}, clear=True),
            patch.object(container.os, "geteuid", return_value=0),
            patch.object(
                container.os,
                "walk",
                return_value=[("/config", ["media"], [".secretkey"])],
            ),
            patch.object(container.os, "chown") as chown,
            patch.object(container.os, "setgroups") as groups,
            patch.object(container.os, "setgid") as gid,
            patch.object(container.os, "setuid") as uid,
        ):
            container.initialize_permissions(config)
        self.assertEqual(chown.call_count, 3)
        self.assertFalse(chown.call_args.kwargs["follow_symlinks"])
        gid.assert_called_once_with(2345)
        uid.assert_called_once_with(1234)
        groups.assert_called_once_with([])
        for values in ({"PUID": "0"}, {"PGID": "-1"}, {"PUID": "invalid"}):
            with patch.dict(os.environ, values, clear=True):
                with self.assertRaises(ValueError):
                    container.initialize_permissions(config)
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(container.os, "geteuid", return_value=911),
            patch.object(container.os, "getegid", return_value=911),
            patch.object(container.os, "chown") as chown,
        ):
            container.initialize_permissions(config)
            chown.assert_not_called()
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(container.os, "geteuid", return_value=1234),
            patch.object(container.os, "getegid", return_value=911),
        ):
            with self.assertRaises(PermissionError):
                container.initialize_permissions(config)

    def test_module_entrypoint(self):
        with (
            patch.dict(os.environ, {"SECRET_KEY": "test"}, clear=True),
            patch("pathlib.Path.mkdir"),
            patch("os.geteuid", return_value=911),
            patch("os.getegid", return_value=911),
            patch("subprocess.run"),
            patch("babybuddy.container_processes.serve") as serve,
            patch("babybuddy.container_nginx.configure_nginx"),
        ):
            runpy.run_module("babybuddy.container", run_name="__main__")
            serve.assert_called_once()

    def test_container_settings_require_secret_and_postgresql(self):
        from babybuddy.settings import base
        from django.core.exceptions import ImproperlyConfigured

        with patch.object(base, "SECRET_KEY", ""):
            with self.assertRaises(ImproperlyConfigured):
                runpy.run_module("babybuddy.settings.container")
        with (
            patch.object(base, "SECRET_KEY", "key"),
            patch.object(
                base, "DATABASES", {"default": {"ENGINE": "django.db.backends.sqlite3"}}
            ),
        ):
            with (
                patch("os.path.isfile", return_value=False),
                self.assertRaisesRegex(ImproperlyConfigured, "Configure PostgreSQL"),
            ):
                runpy.run_module("babybuddy.settings.container")
        database = {
            "default": {"ENGINE": "django.db.backends.postgresql", "NAME": "test"}
        }
        with (
            patch.object(base, "SECRET_KEY", "key"),
            patch.object(base, "DATABASES", database),
        ):
            result = runpy.run_module("babybuddy.settings.container")
        self.assertFalse(result["DEBUG"])
        self.assertFalse(result["LOCAL_SANDBOX"])
        self.assertEqual(result["MEDIA_ROOT"], "/config/media")
        self.assertEqual(result["STATIC_ROOT"], "/config/static")
        self.assertEqual(result["STATICFILES_DIRS"], ["/app/static-source"])
        self.assertEqual(
            result["TIME_ZONE"],
            os.environ.get("TIME_ZONE") or os.environ.get("TZ", "UTC"),
        )
        self.assertIs(result["DATABASES"], database)

    def test_existing_sqlite_database_is_reused_without_creating_another(self):
        from babybuddy.settings import base

        database = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": "/app/old-default.sqlite3",
            }
        }
        with (
            patch.object(base, "SECRET_KEY", "key"),
            patch.object(base, "DATABASES", database),
            patch("os.path.isfile", return_value=True) as exists,
        ):
            result = runpy.run_module("babybuddy.settings.container")
        exists.assert_called_once_with("/config/data/db.sqlite3")
        self.assertEqual(
            result["DATABASES"]["default"]["NAME"], "/config/data/db.sqlite3"
        )
        self.assertEqual(database["default"]["NAME"], "/app/old-default.sqlite3")

    def test_frontend_wrapper_and_refresh_headers(self):
        django = types.ModuleType("babybuddy.wsgi")
        django.application = MagicMock()
        with (
            patch.dict(sys.modules, {"babybuddy.wsgi": django}),
            patch("whitenoise.WhiteNoise") as wrapper,
        ):
            module = runpy.run_module("babybuddy.container_wsgi")
        self.assertIs(wrapper.call_args.args[0], django.application)
        self.assertEqual(wrapper.call_args.kwargs["root"], "/app/frontend-dist")
        self.assertTrue(wrapper.call_args.kwargs["index_file"])
        for url in ("/", "/index.html", "/countdown-sw.js"):
            headers = {}
            module["frontend_headers"](headers, "path", url)
            self.assertEqual(headers["Cache-Control"], "no-cache")
        headers = {}
        module["frontend_headers"](headers, "path", "/_nuxt/hashed.js")
        self.assertEqual(headers, {})
