"""Restore a previously downloaded snapshot without making network requests."""

import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from babybuddy.local_snapshot import restore_snapshot


class Command(BaseCommand):
    help = "Restore an API snapshot into an empty local SQLite sandbox."

    def add_arguments(self, parser):
        parser.add_argument("snapshot", type=Path)
        parser.add_argument("--user", required=True)

    def handle(self, *args, **options):
        user = get_user_model().objects.get(username=options["user"])
        snapshot = json.loads(options["snapshot"].read_text())
        counts = restore_snapshot(snapshot, settings.MEDIA_ROOT, user)
        self.stdout.write(json.dumps(counts, sort_keys=True))
