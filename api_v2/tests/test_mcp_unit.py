import json
from io import BytesIO
from unittest.mock import Mock, patch

from django.http import FileResponse, JsonResponse
from django.test import RequestFactory, SimpleTestCase
from rest_framework.exceptions import AuthenticationFailed

from api_v2 import mcp


class McpTests(SimpleTestCase):
    def setUp(self):
        self.request = RequestFactory().post("/api/v2/mcp/")
        self.request.auth = object()

    def rpc(self, method, **fields):
        return mcp.endpoint(
            self.request,
            mcp.Message(**{"jsonrpc": "2.0", "id": 1, "method": method, **fields}),
        )

    def test_lifecycle(self):
        for method in ("initialize", "ping", "tools/list"):
            self.assertIn("result", json.loads(self.rpc(method).content))
        self.assertEqual(
            self.rpc("notifications/initialized", id=None).status_code, 202
        )
        self.assertEqual(self.rpc("ping", id=None).status_code, 400)
        self.assertEqual(self.rpc("ping", jsonrpc="1").status_code, 400)
        self.assertIn("error", json.loads(self.rpc("unknown").content))
        self.request = RequestFactory().post("/api/v2/mcp/")
        self.request.META["HTTP_MCP_PROTOCOL_VERSION"] = "unknown"
        self.assertEqual(self.rpc("ping").status_code, 400)
        self.request = RequestFactory().post("/api/v2/mcp/")
        self.request.META["HTTP_ORIGIN"] = "https://other.example"
        self.assertEqual(self.rpc("ping").status_code, 403)

    def test_reads_and_errors(self):
        def call(arguments):
            return json.loads(
                self.rpc(
                    "tools/call",
                    params={"name": "workspace_entries", "arguments": arguments},
                ).content
            )

        for invalid in ({}, {"kind": "../account"}, {"unknown": 1}, []):
            self.assertIn("error", call(invalid))
        with patch("api_v2.mcp.resolve") as resolver:
            resolver.return_value.kwargs = {"kind": "feedings"}
            resolver.return_value.func.return_value = JsonResponse({"count": 1})
            self.assertFalse(call({"kind": "feedings", "page": 2})["result"]["isError"])
            inner = resolver.return_value.func.call_args.args[0]
            self.assertIs(inner.user, self.request.auth)
            self.assertEqual(inner.GET["page"], "2")
            self.assertEqual(inner.method, "GET")
            resolver.return_value.func.return_value = JsonResponse({}, status=403)
            self.assertTrue(call({"kind": "feedings"})["result"]["isError"])

    def test_download_window(self):
        path, tool = mcp.catalog()["pdf_reports_download"]
        schema = tool["inputSchema"]
        with patch("api_v2.mcp.resolve") as resolver:
            resolver.return_value.kwargs = {}
            resolver.return_value.func.return_value = FileResponse(BytesIO(b"abcdef"))
            value = mcp.read(
                self.request, path, schema, {"report_id": "id", "offset": 3}
            )
            self.assertEqual(json.loads(value["content"][0]["text"])["base64"], "ZGVm")
            with self.assertRaises(ValueError):
                mcp.read(self.request, path, schema, {"report_id": "id", "offset": -1})

    @patch("api_v2.mcp.TokenAuthentication.authenticate_credentials")
    def test_authentication(self, auth):
        app = Mock(spec=mcp.ConnectedApp)
        auth.return_value = (self.request.auth, app)
        self.assertIs(mcp.Token().authenticate(self.request, "key"), self.request.auth)
        self.assertIs(self.request.audit_app, app)
        auth.side_effect = AuthenticationFailed()
        self.assertIsNone(mcp.Token().authenticate(self.request, "bad"))
