"""Private filesystem boundary; report files are never served as public media."""

from pathlib import Path
from django.conf import settings


def write_pdf(name, content):
    root = Path(settings.PDF_REPORT_ROOT)
    root.mkdir(parents=True, exist_ok=True)
    target = root / name
    temporary = target.with_suffix(".tmp")
    with temporary.open("wb") as stream:
        stream.write(content)
    temporary.chmod(0o600)
    temporary.replace(target)


def open_pdf(name):
    root = Path(settings.PDF_REPORT_ROOT).resolve()
    target = (root / name).resolve()
    if not name or not target.is_relative_to(root):
        raise FileNotFoundError
    return target.open("rb")
