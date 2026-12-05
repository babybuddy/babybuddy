"""Isolated, loopback-only development settings for a copy of production data."""

from pathlib import Path

from .base import *

LOCAL_SANDBOX = True
SANDBOX_ROOT = Path(BASE_DIR) / "data" / "local-sandbox"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": SANDBOX_ROOT / "babybuddy.sqlite3",
    }
}
SECRET_KEY = "local-sandbox-only-do-not-use-these-settings-in-production"
DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]
CSRF_TRUSTED_ORIGINS = ["http://127.0.0.1:3000", "http://localhost:3000"]
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_SSL_REDIRECT = False
SECURE_PROXY_SSL_HEADER = None
CORS_ALLOWED_ORIGINS = []
CORS_ALLOW_ALL_ORIGINS = False
REVERSE_PROXY_AUTH = False
ENABLE_HOME_ASSISTANT_SUPPORT = False
MIDDLEWARE = [
    item for item in MIDDLEWARE if item != "babybuddy.middleware.CustomRemoteUser"
]
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesBackend",
    "django.contrib.auth.backends.ModelBackend",
]
AXES_ENABLED = False
LANGUAGE_CODE = "pt-BR"
TIME_ZONE = "America/Sao_Paulo"
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
MEDIA_ROOT = SANDBOX_ROOT / "media"
MEDIA_URL = "/media/"
STATIC_URL = "/static/"
STATIC_ROOT = SANDBOX_ROOT / "static"
STATICFILES_DIRS = [Path(BASE_DIR) / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
