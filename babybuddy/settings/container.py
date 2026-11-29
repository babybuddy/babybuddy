"""Release settings with persistent local files and environment database configuration."""

from django.core.exceptions import ImproperlyConfigured
from .base import *

if not SECRET_KEY:
    raise ImproperlyConfigured(
        "SECRET_KEY must be configured for the release container."
    )
DEBUG = False
LOCAL_SANDBOX = False
MEDIA_ROOT = "/data/media"
MEDIA_URL = "/media/"
STATIC_ROOT = "/data/static"
STATIC_URL = "/static/"
STATICFILES_DIRS = [os.path.join(BASE_DIR, "static")]
WHITENOISE_USE_FINDERS = False
