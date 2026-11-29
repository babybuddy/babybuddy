"""Release startup unit tests without real processes or database writes."""

import runpy
import unittest
from unittest.mock import patch
from subprocess import CalledProcessError
from babybuddy import container


class ContainerTests(unittest.TestCase):
    def test_initializes_before_starting_services(self):
        with patch.object(container.subprocess, "run") as run, patch.object(
            container.os, "execvp"
        ) as execute:
            container.main()
        self.assertEqual(
            [c.args[0][2] for c in run.call_args_list],
            ["migrate", "createcachetable", "collectstatic"],
        )
        self.assertEqual(
            [c.args[0][3:] for c in run.call_args_list],
            [["--noinput"], [], ["--noinput"]],
        )
        self.assertTrue(all(c.kwargs["check"] for c in run.call_args_list))
        self.assertTrue(
            all(c.args[0][0] == container.sys.executable for c in run.call_args_list)
        )
        execute.assert_called_once_with(
            "supervisord", ["supervisord", "-c", "/app/deploy/release/supervisord.conf"]
        )

    def test_failed_migration_prevents_services(self):
        with patch.object(
            container.subprocess, "run", side_effect=CalledProcessError(1, "migrate")
        ), patch.object(container.os, "execvp") as execute:
            with self.assertRaises(CalledProcessError):
                container.main()
            execute.assert_not_called()

    def test_module_entrypoint(self):
        with patch("subprocess.run"), patch("os.execvp") as execute:
            runpy.run_module("babybuddy.container", run_name="__main__")
            execute.assert_called_once()

    def test_container_settings_require_secret_and_keep_database(self):
        from babybuddy.settings import base
        from django.core.exceptions import ImproperlyConfigured

        with patch.object(base, "SECRET_KEY", ""):
            with self.assertRaises(ImproperlyConfigured):
                runpy.run_module("babybuddy.settings.container")
        database = {
            "default": {"ENGINE": "django.db.backends.postgresql", "NAME": "test"}
        }
        with patch.object(base, "SECRET_KEY", "test-secret"), patch.object(
            base, "DATABASES", database
        ):
            result = runpy.run_module("babybuddy.settings.container")
        self.assertFalse(result["DEBUG"])
        self.assertFalse(result["LOCAL_SANDBOX"])
        self.assertEqual(result["MEDIA_ROOT"], "/data/media")
        self.assertIs(result["DATABASES"], database)

    def test_production_rejects_sqlite_fallback(self):
        from babybuddy.settings import base
        from django.core.exceptions import ImproperlyConfigured

        with patch.object(base, "SECRET_KEY", "test-secret"), patch.object(
            base, "DATABASES", {"default": {"ENGINE": "django.db.backends.sqlite3"}}
        ):
            with self.assertRaisesRegex(ImproperlyConfigured, "requires PostgreSQL"):
                runpy.run_module("babybuddy.settings.container")
