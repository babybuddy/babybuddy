import json
from datetime import date

from core.models import Child
from django.contrib.auth.models import Permission
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token

from babybuddy import connected_apps


class McpIntegrationTests(TestCase):
    def test_token_permissions_and_revocation(self):
        user = get_user_model().objects.create_user("mcp-reader")
        user.user_permissions.clear()
        user.groups.clear()
        legacy = Token.objects.create(user=user)
        connection = connected_apps.create_app(user, "MCP", "http://testserver", {})

        def call(key, name="workspace_entries", arguments=None):
            return self.client.post(
                "/api/v2/mcp/",
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": name, "arguments": arguments or {}},
                },
                content_type="application/json",
                HTTP_AUTHORIZATION=f"Bearer {key}",
            )

        self.client.force_login(user)
        for key in (legacy.key, connection["key"]):
            self.assertFalse(
                call(key, "workspace_workspace").json()["result"]["isError"]
            )
            self.assertTrue(
                call(key, arguments={"kind": "children"}).json()["result"]["isError"]
            )
        child = Child.objects.create(first_name="Sample", birth_date=date(2024, 1, 1))
        user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="core", codename="view_child"
            )
        )
        result = call(connection["key"], arguments={"kind": "children"}).json()[
            "result"
        ]
        self.assertEqual(
            json.loads(result["content"][0]["text"])["rows"][0]["id"], child.pk
        )
        self.client.post(f'/api/v2/connected-apps/{connection["app"]["id"]}/revoke/')
        self.assertEqual(call(connection["key"]).status_code, 401)
