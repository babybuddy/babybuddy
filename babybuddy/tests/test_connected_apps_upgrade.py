"""Upgrade an existing installation without replacing its users or tokens."""

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class ConnectedAppsUpgradeTests(TransactionTestCase):
    def test_existing_token_and_user_survive_additive_migration(self):
        executor = MigrationExecutor(connection)
        previous = [("babybuddy", "0039_settings_feeding_volume_unit_and_more")]
        latest = executor.loader.graph.leaf_nodes()
        executor.migrate(previous)
        try:
            state = executor.loader.project_state(previous).apps
            user = state.get_model("auth", "User").objects.create(
                username="upgrade-user"
            )
            token_model = executor.loader.project_state(latest).apps.get_model(
                "authtoken", "Token"
            )
            token_model.objects.create(user_id=user.pk, key="e" * 40)
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(latest)
        from django.contrib.auth import get_user_model
        from rest_framework.authtoken.models import Token
        from babybuddy.connected_app_models import ConnectedApp

        self.assertTrue(
            get_user_model()
            .objects.filter(pk=user.pk, username="upgrade-user")
            .exists()
        )
        self.assertEqual(Token.objects.get(user_id=user.pk).key, "e" * 40)
        self.assertEqual(ConnectedApp.objects.count(), 0)
