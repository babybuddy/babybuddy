"""Private error reports for installations that configure BUGSINK_DSN."""

import json
import re

import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration


def safe_event(event, hint):
    result = {
        key: event[key]
        for key in ("event_id", "timestamp", "platform", "level", "release")
        if key in event
    }
    exceptions = []
    for exc in event.get("exception", {}).get("values", []):
        frames = [
            {
                k: frame[k]
                for k in ("module", "function", "lineno", "in_app")
                if k in frame
            }
            for frame in exc.get("stacktrace", {}).get("frames", [])
        ]
        exceptions.append(
            {
                "type": exc["type"],
                "value": exc["type"],
                "stacktrace": {"frames": frames},
            }
        )
    if exceptions:
        result["exception"] = {"values": exceptions}
    elif event.get("message") == "Django API validation failed":
        result["message"] = event["message"]
    else:
        return None
    result["tags"] = {
        k: v
        for k, v in event.get("tags", {}).items()
        if k in ("route", "resource", "fields", "http_status")
    }
    return result


def configure(dsn):
    if dsn:
        sentry_sdk.init(
            dsn=dsn,
            integrations=[DjangoIntegration()],
            before_send=safe_event,
            send_default_pii=False,
            max_request_body_size="never",
            include_local_variables=False,
            max_breadcrumbs=0,
            auto_session_tracking=False,
            traces_sample_rate=0,
        )


def validation_reports(get_response):
    def handle(request):
        response = get_response(request)
        if response.status_code == 422 and request.path_info.startswith("/api/v2/"):
            match = request.resolver_match
            tags = {"http_status": "422", "route": match.route if match else "unknown"}
            from dashboard.workspace.catalog import RESOURCES

            kind = match.kwargs.get("kind") if match else None
            if kind in {resource.kind for resource in RESOURCES}:
                tags["resource"] = kind
            if (
                response.get("Content-Type", "").startswith("application/json")
                and not response.streaming
            ):
                try:
                    data = json.loads(response.content)
                except (ValueError, UnicodeError):
                    data = None
                errors = data.get("errors") if isinstance(data, dict) else None
                if isinstance(errors, dict):
                    tags["fields"] = ",".join(
                        key
                        for key in sorted(errors)
                        if re.fullmatch(r"[a-z_]{1,48}", key)
                    )[:200]
            sentry_sdk.capture_message(
                "Django API validation failed", level="warning", tags=tags
            )
        return response

    return handle
