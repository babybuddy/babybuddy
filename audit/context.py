"""Request-local attribution without retaining credentials or request bodies."""

from contextlib import contextmanager
from contextvars import ContextVar
from uuid import uuid4

_context = ContextVar("audit_context", default=None)


@contextmanager
def audit_context(*, request=None, user=None, source="system"):
    token = _context.set(
        {"request": request, "user": user, "source": source, "request_id": uuid4()}
    )
    try:
        yield
    finally:
        _context.reset(token)


def attribution(user=None, request=None):
    context = _context.get() or {}
    request = request if request is not None else context.get("request")
    user = user if user is not None else context.get("user")
    source = context.get("source", "system")
    app = None
    if request is not None:
        user = user if user is not None else getattr(request, "user", None)
        source = (
            "api"
            if request.path_info.startswith("/api/")
            and not request.path_info.startswith("/api/v2/")
            else "web"
        )
        app = getattr(request, "audit_app", None)
    authenticated = user is not None and user.is_authenticated
    return {
        "actor_id": str(user.pk) if authenticated else "",
        "actor_name": user.get_username() if authenticated else "",
        "source": "connected_app" if app is not None else source,
        "app_id": str(app.pk) if app is not None else "",
        "app_name": app.name if app is not None else "",
        "request_id": context.get("request_id"),
    }
