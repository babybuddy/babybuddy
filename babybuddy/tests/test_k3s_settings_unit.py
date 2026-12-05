import importlib
import os
import sys
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase


class K3sSettingsUnitTests(SimpleTestCase):
    def test_requires_a_separate_secret_and_preserves_data_isolation(self):
        name = "babybuddy.settings.k3s_test"
        for secret in ("", "too-short"):
            sys.modules.pop(name, None)
            with patch.dict(os.environ, {"SECRET_KEY": secret}):
                with self.assertRaisesMessage(
                    ImproperlyConfigured, "dedicated SECRET_KEY"
                ):
                    importlib.import_module(name)
        with patch.dict(
            os.environ, {"SECRET_KEY": "s" * 64, "DATABASE_URL": "postgresql://unused"}
        ):
            settings = importlib.import_module(name)
        self.assertEqual(settings.SECRET_KEY, "s" * 64)
        self.assertFalse(settings.DEBUG)
        self.assertTrue(settings.LOCAL_SANDBOX)
        self.assertEqual(
            settings.DATABASES["default"]["ENGINE"], "django.db.backends.sqlite3"
        )
        self.assertEqual(
            settings.DATABASES["default"]["NAME"],
            settings.SANDBOX_ROOT / "babybuddy.sqlite3",
        )
        self.assertEqual(settings.MEDIA_ROOT, settings.SANDBOX_ROOT / "media")
        self.assertEqual(
            settings.STATIC_ROOT, settings.Path(settings.BASE_DIR) / "static"
        )
        self.assertEqual(settings.STATICFILES_DIRS, [])
        self.assertFalse(settings.WHITENOISE_USE_FINDERS)
        self.assertEqual(
            settings.ALLOWED_HOSTS, ["127.0.0.1", "localhost", "testserver"]
        )
