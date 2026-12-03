"""Bound request attribution and atomic mutation capture."""

from contextlib import nullcontext
from django.db import transaction

from .context import audit_context


class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Public read-only probes keep their no-database contract.
        mutating = request.method not in ("GET", "HEAD", "OPTIONS")
        with audit_context(request=request):
            with transaction.atomic() if mutating else nullcontext():
                response = self.get_response(request)
                if mutating and response.status_code >= 500:
                    transaction.set_rollback(True)
                return response
