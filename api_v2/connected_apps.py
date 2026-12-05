"""Session-only management of the current user's connected applications."""

from datetime import datetime

from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.csrf import csrf_protect
from ninja import Router, Schema
from ninja.security import django_auth

from babybuddy import connected_apps as services
from .workspace import errors

router = Router(tags=["Connected apps"], auth=django_auth)


class NameInput(Schema):
    name: str


class AppOutput(Schema):
    id: int
    name: str
    created_at: datetime
    last_used_at: datetime | None
    revoked_at: datetime | None


class PairingOutput(Schema):
    app: AppOutput
    key: str
    device: str
    qr: str


def pairing_context(request):
    cookies = {}
    if getattr(request, "is_homeassistant_ingress_request", False):
        ingress = request.COOKIES.get("ingress_session")
        if ingress:
            cookies["ingress_session"] = ingress
    return request.build_absolute_uri(reverse("babybuddy:root-router")), cookies


def private_response(data):
    response = JsonResponse(data, safe=not isinstance(data, list))
    response["Cache-Control"] = "no-store"
    return response


@router.get("/connected-apps/", response=list[AppOutput])
@errors
def index(request):
    return private_response(services.list_apps(request.user))


@router.post("/connected-apps/", response=PairingOutput)
@csrf_protect
@errors
def create(request, payload: NameInput):
    return private_response(
        services.create_app(request.user, payload.name, *pairing_context(request))
    )


@router.post("/connected-apps/{app_id}/rename/", response=AppOutput)
@csrf_protect
@errors
def rename(request, app_id: int, payload: NameInput):
    return private_response(services.rename_app(request.user, app_id, payload.name))


@router.post("/connected-apps/{app_id}/replace/", response=PairingOutput)
@csrf_protect
@errors
def replace(request, app_id: int):
    return private_response(
        services.replace_token(request.user, app_id, *pairing_context(request))
    )


@router.post("/connected-apps/{app_id}/revoke/", response=AppOutput)
@csrf_protect
@errors
def revoke(request, app_id: int):
    return private_response(services.revoke_app(request.user, app_id))
