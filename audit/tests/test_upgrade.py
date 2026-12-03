"""Install auditing over existing records without synthesizing their past."""

from datetime import date
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class AuditUpgradeTests(TransactionTestCase):
    def test_existing_data_survives_and_only_future_changes_are_recorded(self):
        executor = MigrationExecutor(connection)
        executor.migrate([("audit", None)])
        try:
            targets = [
                target
                for target in executor.loader.graph.leaf_nodes()
                if target[0] != "audit"
            ]
            historical = executor.loader.project_state(targets).apps
            child = historical.get_model("core", "Child").objects.create(
                first_name="Existing",
                last_name="Child",
                birth_date=date(2026, 1, 1),
                slug="existing-child",
            )
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
            from core.models import Child
            from audit.models import AuditEvent

            current = Child.objects.get(pk=child.pk)
            self.assertEqual(current.first_name, "Existing")
            self.assertFalse(AuditEvent.objects.exists())
            current.first_name = "Updated"
            current.save(update_fields=["first_name"])
            event = AuditEvent.objects.get()
            self.assertEqual(event.action, "updated")
            self.assertEqual(
                event.changes,
                {"first_name": {"before": "Existing", "after": "Updated"}},
            )
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
