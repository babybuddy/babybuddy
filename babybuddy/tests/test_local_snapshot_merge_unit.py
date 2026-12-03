"""Local merge keeps new local fields, validates destination and never deletes rows."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from django.test import SimpleTestCase, override_settings
from django.core.exceptions import ValidationError
from babybuddy import local_snapshot_merge as merge


@override_settings(
    LOCAL_SANDBOX=True,
    BASE_DIR="/repo",
    MEDIA_ROOT="/repo/media",
    DATABASES={
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": "/repo/data/local-sandbox/babybuddy.sqlite3",
        }
    },
)
class SnapshotMergeTests(SimpleTestCase):
    def test_merges_only_supplied_fields_and_preserves_relationships_and_audit(self):
        prepared = {
            "children": [({"id": 1, "first_name": "Baby"}, [])],
            "tags": [({"slug": "tag", "name": "Tag", "last_used": "timestamp"}, [])],
            "weight": [({"id": 2, "weight": 4}, ["Tag"])],
            "timers": [({"id": 3, "user_id": 99}, [])],
        }
        models = {name: MagicMock() for name in prepared}
        for i, model in enumerate(models.values()):
            model.objects.update_or_create.return_value = (MagicMock(pk=i), i == 0)
        with (
            patch.object(merge, "prepare_records", return_value=prepared),
            patch.object(merge, "RESOURCE_MODELS", models),
            patch.object(merge.transaction, "atomic"),
        ):
            counts = merge.merge_snapshot({}, "/repo/media", SimpleNamespace(pk=8))
        self.assertEqual(counts["children"], {"created": 1, "updated": 0})
        self.assertEqual(counts["weight"], {"created": 0, "updated": 1})
        models["children"].objects.update_or_create.assert_called_once_with(
            pk=1, defaults={"first_name": "Baby"}
        )
        models["weight"].objects.update_or_create.assert_called_once_with(
            pk=2, defaults={"weight": 4, "unit": ""}
        )
        models["weight"].objects.update_or_create.return_value[
            0
        ].tags.set.assert_called_once_with(["Tag"])
        models["timers"].objects.update_or_create.assert_called_once_with(
            pk=3, defaults={"user_id": 8}
        )
        models["tags"].objects.filter.return_value.update.assert_called_once_with(
            last_used="timestamp"
        )
        self.assertEqual(prepared["weight"][0][0], {"id": 2, "weight": 4})
        for model in models.values():
            model.objects.delete.assert_not_called()

    def test_refuses_other_databases_media_and_non_sandbox_settings(self):
        for changes, media in [
            ({"LOCAL_SANDBOX": False}, "/repo/media"),
            ({}, "/elsewhere"),
            (
                {
                    "DATABASES": {
                        "default": {
                            "ENGINE": "other",
                            "NAME": "/repo/data/local-sandbox/babybuddy.sqlite3",
                        }
                    }
                },
                "/repo/media",
            ),
            (
                {
                    "DATABASES": {
                        "default": {
                            "ENGINE": "django.db.backends.sqlite3",
                            "NAME": "/production.sqlite3",
                        }
                    }
                },
                "/repo/media",
            ),
        ]:
            with override_settings(**changes), self.assertRaises(ValidationError):
                merge.merge_snapshot({}, media, SimpleNamespace(pk=1))
