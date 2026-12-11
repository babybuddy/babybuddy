"""Stateless, token-authenticated MCP access to Baby Buddy read operations."""

import base64
import json
import re
from copy import copy
from functools import lru_cache

from django.http import HttpResponse, JsonResponse, QueryDict
from django.urls import resolve
from ninja import Router, Schema
from ninja.security import HttpBearer
from rest_framework.exceptions import AuthenticationFailed

from api.authentication import TokenAuthentication
from babybuddy.connected_app_models import ConnectedApp
from babybuddy import mcp_oauth

VERSION = "2025-06-18"
# Only reviewed reads. Account secrets and event streams are excluded.
PATHS = """
/workspace/ /workspace/history/ /workspace/resources/{kind}/
/workspace/resources/{kind}/{pk}/ /workspace/timers/{pk}/status/
/dashboard/ /activity-charts/ /upcoming/ /calendar/ /treatments/
/countdowns/ /countdowns/{pk}/ /reports/ /reports/{report_id}/
/custom-activities/ /custom-activities/entries/ /overview/activity-summary/
/baths/summary/ /pdf-reports/ /measurements/bmi-estimates/
/measurements/growth/{kind}/ /milestones/ /overview/latest-activities/
/feeding-summary/ /audit/ /care-insights/ /children/{child_id}/diaper-inventory/
/diaper-inventory/alerts/ /pdf-reports/{report_id}/download/
/notes/{note_id}/attachments/{attachment_id}/
""".split()


class Token(HttpBearer):
    def __call__(self, request):
        user = super().__call__(request)
        if user is None:
            raise mcp_oauth.MissingCredential
        return user

    def authenticate(self, request, token):
        if token.startswith(mcp_oauth.PREFIX):
            return mcp_oauth.authenticate(request)
        try:
            user, credential = TokenAuthentication().authenticate_credentials(token)
        except AuthenticationFailed:
            return None
        if isinstance(credential, ConnectedApp):
            request.audit_app = credential
        return user


router = Router(tags=["MCP"], auth=Token())


class Message(Schema):
    jsonrpc: str
    method: str
    id: int | str | None = None
    params: dict | None = None


@lru_cache(maxsize=1)
def catalog():
    from .api import api

    paths = api.get_openapi_schema(path_prefix="")["paths"]
    tools = {}
    for path in PATHS:
        operation = paths[path]["get"]
        name = operation["operationId"].removeprefix("api_v2_")
        params = operation.get("parameters", [])
        tools[name] = (
            path,
            {
                "name": name,
                "description": f'{operation["summary"]} (GET {path})',
                "inputSchema": {
                    "type": "object",
                    "properties": {p["name"]: p["schema"] for p in params},
                    "required": [p["name"] for p in params if p["required"]],
                    "additionalProperties": False,
                },
                "annotations": {"readOnlyHint": True},
            },
        )
        if name in ("pdf_reports_download", "note_attachments_download"):
            tools[name][1]["inputSchema"]["properties"]["offset"] = {
                "type": "integer",
                "minimum": 0,
                "maximum": 2**53 - 1,
                "default": 0,
                "description": "Byte offset. Follow next_offset until null.",
            }
    return tools


def file_chunk(response, offset):
    with response.file_to_stream as stream:
        stream.seek(offset)
        size = 192 * 1024
        data = stream.read(size + 1)
    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(
                    {
                        "offset": offset,
                        "base64": base64.b64encode(data[:size]).decode("ascii"),
                        "next_offset": offset + size if len(data) > size else None,
                        "content_type": response["Content-Type"],
                    }
                ),
            }
        ]
    }


def read(request, path, schema, arguments):
    if not isinstance(arguments, dict) or (
        arguments.keys() - schema["properties"].keys()
        or set(schema["required"]) - arguments.keys()
    ):
        raise ValueError
    if getattr(request, "mcp_delegated", False) and arguments.get("kind") == "users":
        return {
            "isError": True,
            "content": [{"type": "text", "text": "Permission denied"}],
        }
    arguments = dict(arguments)
    offset = arguments.pop("offset", 0)
    if type(offset) is not int or not 0 <= offset < 2**53:
        raise ValueError
    query = QueryDict(mutable=True)
    for key, value in arguments.items():
        if "{" + key + "}" in path:
            if not re.fullmatch(r"[A-Za-z0-9_-]+", str(value)):
                raise ValueError
            path = path.replace("{" + key + "}", str(value))
        elif value is not None:
            query[key] = str(value)
    inner = copy(request)
    inner.path_info = request.path_info.rstrip("/").removesuffix("mcp") + path.lstrip(
        "/"
    )
    inner.path = request.path.rstrip("/").removesuffix("mcp") + path.lstrip("/")
    inner.method, inner.GET, inner.user = "GET", query, request.auth
    inner.session = (
        {"connected_app": True}
        if getattr(request, "audit_app", None)
        or getattr(request, "mcp_delegated", False)
        else {}
    )
    inner.resolver_match = match = resolve(inner.path_info)
    response = match.func(inner, **match.kwargs)
    if response.streaming:
        return file_chunk(response, offset)
    return {
        "isError": response.status_code >= 400,
        "content": [
            {
                "type": "text",
                "text": (
                    response.content.decode()
                    if response.status_code < 500
                    else "Internal server error"
                ),
            }
        ],
    }


@router.post("/mcp", url_name="mcp-no-slash", include_in_schema=False)
@router.post("/mcp/", url_name="mcp")
def endpoint(request, payload: Message):
    base = {"jsonrpc": "2.0", "id": payload.id}

    def error(code, message, status=200):
        return JsonResponse(
            {**base, "error": {"code": code, "message": message}}, status=status
        )

    origin = request.headers.get("Origin")
    if origin is not None and origin != request.build_absolute_uri("/").rstrip("/"):
        return error(-32600, "Invalid origin", 403)
    if request.headers.get("MCP-Protocol-Version", VERSION) != VERSION:
        return error(-32600, "Unsupported protocol version", 400)
    if payload.jsonrpc != "2.0":
        return error(-32600, "Invalid request", 400)
    if payload.id is None:
        if payload.method.startswith("notifications/"):
            return HttpResponse(status=202)
        return error(-32600, "Missing request ID", 400)
    if payload.method == "initialize":
        result = {
            "protocolVersion": VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "babybuddy", "version": "1.0"},
        }
    elif payload.method == "ping":
        result = {}
    elif payload.method == "tools/list":
        result = {"tools": [tool for _, tool in catalog().values()]}
    elif payload.method == "tools/call":
        params = payload.params or {}
        try:
            path, tool = catalog()[params["name"]]
            result = read(
                request, path, tool["inputSchema"], params.get("arguments", {})
            )
        except (KeyError, TypeError, ValueError):
            return error(-32602, "Invalid tool or arguments")
    else:
        return error(-32601, "Method not found")
    return JsonResponse(
        {**base, "result": result}, headers={"Cache-Control": "no-store"}
    )
