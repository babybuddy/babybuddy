"""Public latest APK, authenticated versioned downloads and staff-only publication."""

from datetime import datetime
from django.http import FileResponse, Http404
from django.urls import reverse
from django.views.decorators.csrf import csrf_protect
from ninja import File, Form, Router, Schema
from ninja.files import UploadedFile
from babybuddy import app_releases as services
from babybuddy.app_release_models import AppRelease
from .workspace import errors

router = Router(tags=["App updates"])


class ReleaseOutput(Schema):
    id: int
    package_name: str
    version_code: int
    version_name: str
    certificate_sha256: str
    sha256: str
    size: int
    notes: str
    status: str
    created_at: datetime
    published_at: datetime | None
    download_url: str


class ReleaseList(Schema):
    releases: list[ReleaseOutput]


class UpdateOutput(Schema):
    release: ReleaseOutput | None


class StatusInput(Schema):
    status: str


def serialize(release):
    result = {
        field: getattr(release, field)
        for field in ReleaseOutput.model_fields
        if field != "download_url"
    }
    result["download_url"] = reverse(
        "api-v2:app-release-download", kwargs={"release_id": release.pk}
    )
    return result


@router.get("/app-updates/", response=UpdateOutput)
@errors
def check(request, version_code: int, certificate_sha256: str):
    release = services.latest(version_code, certificate_sha256)
    return {"release": serialize(release) if release else None}


@router.get("/app-releases/", response=ReleaseList)
@errors
def index(request):
    services.require_admin(request.user)
    return {"releases": [serialize(row) for row in AppRelease.objects.all()]}


@router.post("/app-releases/", response=ReleaseOutput)
@csrf_protect
@errors
def upload(request, apk: File[UploadedFile], notes: Form[str] = ""):
    return serialize(services.upload(request.user, apk, notes))


@router.post("/app-releases/{release_id}/status/", response=ReleaseOutput)
@csrf_protect
@errors
def status(request, release_id: int, payload: StatusInput):
    return serialize(services.set_status(request.user, release_id, payload.status))


@router.get("/app-releases/latest/download/", auth=None, url_name="latest-apk")
def latest_apk(request) -> FileResponse:
    release = services.latest_published()
    if release is None:
        raise Http404
    return apk_response(release)


@router.get("/app-releases/{release_id}/download/", url_name="app-release-download")
@errors
def download(request, release_id: int):
    release = AppRelease.objects.get(pk=release_id, status="published")
    return apk_response(release)


def apk_response(release: AppRelease) -> FileResponse:
    try:
        stream = release.file.open("rb")
    except FileNotFoundError as error:
        raise Http404 from error
    response = FileResponse(
        stream,
        as_attachment=True,
        filename=f"babybuddy-{release.version_name}.apk",
        content_type="application/vnd.android.package-archive",
    )
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response
