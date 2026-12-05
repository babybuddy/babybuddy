"""Release settings with persistent local files and environment database configuration."""

from django.core.exceptions import ImproperlyConfigured
from .base import *

if not SECRET_KEY:
    raise ImproperlyConfigured(
        "SECRET_KEY must be configured for the release container."
    )
if DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3":
    legacy_database = "/config/data/db.sqlite3"
    if not os.path.isfile(legacy_database):
        raise ImproperlyConfigured(
            "Configure PostgreSQL or mount the existing /config/data/db.sqlite3 database."
        )
    DATABASES = {"default": {**DATABASES["default"], "NAME": legacy_database}}
TIME_ZONE = os.environ.get("TIME_ZONE") or os.environ.get("TZ", "UTC")
DEBUG = False
LOCAL_SANDBOX = False
MEDIA_ROOT = "/config/media"
MEDIA_URL = "/media/"
STATIC_ROOT = "/config/static"
STATIC_URL = "/static/"
STATICFILES_DIRS = ["/app/static-source"]
WHITENOISE_USE_FINDERS = False

MIDDLEWARE = [*MIDDLEWARE, "babybuddy.container_media.MediaFiles"]
PDF_REPORT_ROOT = "/config/reports"
