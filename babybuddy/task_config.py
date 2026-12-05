"""Shared task configuration for Django and the shell-free supervisor."""


def task_settings(environ):
    external = environ.get("VALKEY_URL", "").strip()
    valkey = external or "redis://127.0.0.1:6379/0"
    enabled = environ.get("CELERY_ENABLED", "true").strip().lower()
    if enabled not in ("true", "false", "1", "0"):
        raise ValueError("CELERY_ENABLED must be true or false.")
    return {
        "CELERY_ENABLED": enabled in ("true", "1"),
        "VALKEY_URL": valkey,
        "VALKEY_INTERNAL": not external,
        "CELERY_BROKER_URL": environ.get("CELERY_BROKER_URL", "").strip() or valkey,
        "CELERY_BROKER_TRANSPORT_OPTIONS": {
            "visibility_timeout": 900,
            "global_keyprefix": "babybuddy:tasks:",
        },
        "CELERY_TASK_IGNORE_RESULT": True,
        "CELERY_TASK_DEFAULT_QUEUE": "pdf-reports",
        "CELERY_TASK_SERIALIZER": "json",
        "CELERY_ACCEPT_CONTENT": ["json"],
        "CELERY_WORKER_PREFETCH_MULTIPLIER": 1,
        "CELERY_TASK_SOFT_TIME_LIMIT": 540,
        "CELERY_TASK_TIME_LIMIT": 600,
        "CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP": True,
        "CELERY_BROKER_CONNECTION_TIMEOUT": 3,
    }
