"""Celery application; domain services remain independent of the task runner."""

import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "babybuddy.settings.base")
app = Celery("babybuddy")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
