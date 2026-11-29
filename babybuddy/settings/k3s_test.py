"""Isolated SQLite test deployment, reachable through a loopback port-forward."""

import os

from django.core.exceptions import ImproperlyConfigured

from .sandbox import *

SECRET_KEY = os.environ.get("SECRET_KEY", "")
if len(SECRET_KEY) < 50:
    raise ImproperlyConfigured("The test deployment requires a dedicated SECRET_KEY.")
DEBUG = False
STATIC_ROOT = Path(BASE_DIR) / "static"
STATICFILES_DIRS = []
WHITENOISE_USE_FINDERS = False
