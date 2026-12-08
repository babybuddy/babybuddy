from typing import Literal

from django.http import HttpRequest
from ninja import Router, Schema

router = Router(tags=["Health"])


class HealthResponse(Schema):
    status: Literal["ok"]


@router.get("/health/", response=HealthResponse, auth=None, url_name="health")
def health(request: HttpRequest) -> HealthResponse:
    """Report application liveness without accessing storage or external services."""
    return HealthResponse(status="ok")
