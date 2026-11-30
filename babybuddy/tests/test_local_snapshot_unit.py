import hashlib
import importlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, override_settings

from babybuddy import local_snapshot
from babybuddy.management.commands.restore_local_snapshot import Command


class SnapshotUnitTests(SimpleTestCase):
    def test_only_an_empty_fixed_sqlite_sandbox_is_accepted(self):
        model = Mock()
        model.objects.exists.return_value = False
        config = {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": "/repo/data/local-sandbox/babybuddy.sqlite3",
        }
        with patch.object(local_snapshot, "RESOURCE_MODELS", {"children": model}):
            with override_settings(
                LOCAL_SANDBOX=True, BASE_DIR="/repo", DATABASES={"default": config}
            ):
                local_snapshot.check_destination()
                model.objects.exists.return_value = True
                with self.assertRaisesMessage(
                    ValidationError, "Existing data was preserved"
                ):
                    local_snapshot.check_destination()
            for flag, engine, name in [
                (False, config["ENGINE"], config["NAME"]),
                (True, "postgresql", config["NAME"]),
                (True, config["ENGINE"], "/tmp/other.db"),
            ]:
                with (
                    self.subTest(flag=flag, engine=engine, name=name),
                    override_settings(
                        LOCAL_SANDBOX=flag,
                        BASE_DIR="/repo",
                        DATABASES={"default": {"ENGINE": engine, "NAME": name}},
                    ),
                ):
                    with self.assertRaisesMessage(ValidationError, "isolated sandbox"):
                        local_snapshot.check_destination()

    def test_prepares_typed_fields_relations_tags_and_timer_owner(self):
        snapshot = {
            "resources": {
                "children": [
                    {
                        "id": 1,
                        "first_name": "Baby",
                        "birth_date": "2026-01-01",
                        "picture": None,
                    }
                ],
                "feedings": [
                    {
                        "id": 2,
                        "child": 1,
                        "start": "2026-01-02T10:00:00Z",
                        "duration": "00:10:00",
                        "tags": ["Test"],
                    }
                ],
                "timers": [{"id": 1, "user": 999, "child": 1}],
            }
        }
        result = local_snapshot.prepare_records(snapshot, "/media")
        self.assertEqual(result["children"][0][0]["birth_date"].year, 2026)
        self.assertEqual(result["feedings"][0][0]["child_id"], 1)
        self.assertEqual(result["feedings"][0][1], ["Test"])
        self.assertNotIn("user_id", result["timers"][0][0])
        self.assertNotIn("duration", result["feedings"][0][0])

    def test_rejects_unknown_resources_and_fields(self):
        for resources in ({"users": []}, {"children": [{"unknown": 1}]}):
            with self.subTest(resources=resources), self.assertRaises(ValidationError):
                local_snapshot.prepare_records({"resources": resources}, "/media")

    def test_validates_media_paths_and_checksums_before_writes(self):
        asset = {
            "path": "children/1.jpg",
            "sha256": hashlib.sha256(b"picture").hexdigest(),
        }
        snapshot = {
            "resources": {
                "children": [{"id": 1, "picture": "https://remote/photo.jpg"}]
            },
            "media": {"children:1:picture": asset},
        }
        with (
            patch.object(Path, "is_file", return_value=True),
            patch.object(Path, "read_bytes", return_value=b"picture"),
        ):
            result = local_snapshot.prepare_records(snapshot, "/media")
            self.assertEqual(result["children"][0][0]["picture"], "children/1.jpg")
            asset["sha256"] = "invalid"
            with self.assertRaisesMessage(ValidationError, "checksum"):
                local_snapshot.prepare_records(snapshot, "/media")
            asset["path"] = "../outside.jpg"
            with self.assertRaisesMessage(ValidationError, "unsafe"):
                local_snapshot.prepare_records(snapshot, "/media")
        asset["path"] = "missing.jpg"
        with (
            patch.object(Path, "is_file", return_value=False),
            self.assertRaisesMessage(ValidationError, "missing"),
        ):
            local_snapshot.prepare_records(snapshot, "/media")

    @override_settings(MEDIA_ROOT="/media")
    def test_restores_in_a_transaction_with_local_owner_and_timestamps(self):
        tag, timer = Mock(), Mock()
        prepared = {
            "tags": [({"last_used": "stamp"}, [])],
            "timers": [({"id": 9}, ["Test"])],
        }
        with (
            patch.object(local_snapshot, "check_destination") as check,
            patch.object(local_snapshot, "prepare_records", return_value=prepared),
            patch.object(
                local_snapshot, "RESOURCE_MODELS", {"tags": tag, "timers": timer}
            ),
            patch.object(local_snapshot.transaction, "atomic") as atomic,
        ):
            counts = local_snapshot.restore_snapshot(
                {}, "/media", SimpleNamespace(pk=7)
            )
            self.assertEqual(counts, {"tags": 1, "timers": 1})
            self.assertEqual(check.call_count, 2)
            atomic.return_value.__enter__.assert_called_once()
            timer.objects.create.assert_called_once_with(id=9, user_id=7)
            timer.objects.create.return_value.tags.set.assert_called_once_with(["Test"])
            tag.objects.filter.return_value.update.assert_called_once_with(
                last_used="stamp"
            )
            with self.assertRaisesMessage(ValidationError, "sandbox media"):
                local_snapshot.restore_snapshot({}, "/wrong", SimpleNamespace(pk=7))

    def test_management_command_reads_snapshot_and_invokes_service(self):
        command = Command()
        parser = Mock()
        command.add_arguments(parser)
        self.assertEqual(parser.add_argument.call_count, 2)
        path = Mock()
        path.read_text.return_value = '{"resources": {}}'
        with (
            patch(
                "babybuddy.management.commands.restore_local_snapshot.get_user_model"
            ) as users,
            patch(
                "babybuddy.management.commands.restore_local_snapshot.restore_snapshot",
                return_value={"children": 1},
            ) as restore,
            patch.object(command.stdout, "write") as write,
        ):
            command.handle(snapshot=path, user="local")
            restore.assert_called_once_with(
                {"resources": {}},
                local_snapshot.settings.MEDIA_ROOT,
                users.return_value.objects.get.return_value,
            )
            write.assert_called_once_with('{"children": 1}')

    def test_sandbox_settings_override_external_services(self):
        module = importlib.import_module("babybuddy.settings.sandbox")
        self.assertEqual(
            module.DATABASES["default"]["ENGINE"], "django.db.backends.sqlite3"
        )
        self.assertEqual(
            module.STORAGES["default"]["BACKEND"],
            "django.core.files.storage.FileSystemStorage",
        )
        self.assertEqual(module.ALLOWED_HOSTS, ["127.0.0.1", "localhost", "testserver"])
        self.assertFalse(module.ENABLE_HOME_ASSISTANT_SUPPORT)
        self.assertEqual(module.STATIC_ROOT, module.SANDBOX_ROOT / "static")
        self.assertEqual(module.STATICFILES_DIRS, [Path(module.BASE_DIR) / "static"])
        self.assertNotIn("babybuddy.middleware.CustomRemoteUser", module.MIDDLEWARE)
