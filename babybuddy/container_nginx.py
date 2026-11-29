"""Install compatible persistent Nginx site configuration without losing overrides."""

from pathlib import Path


def configure_nginx(config=Path("/config"), templates=Path("/app/nginx")):
    root = config / "nginx"
    for directory in (
        "run",
        "site-confs",
        "tmp/client",
        "tmp/proxy",
        "tmp/fastcgi",
        "tmp/uwsgi",
        "tmp/scgi",
    ):
        (root / directory).mkdir(parents=True, exist_ok=True)
    site = root / "site-confs/default.conf"
    current = site.read_text() if site.exists() else None
    desired = (templates / "default.conf").read_text()
    if current == desired:
        return
    if current is not None:
        legacy = (templates / "legacy-default.conf").read_text()
        if current.strip() != legacy.strip():
            raise RuntimeError(
                "Custom /config/nginx/site-confs/default.conf requires migration to the bundled /app/nginx/default.conf; existing file was preserved."
            )
        backup = site.with_suffix(".conf.pre-1.0.4")
        if not backup.exists():
            backup.write_text(current)
    temporary = site.with_suffix(".conf.tmp")
    temporary.write_text(desired)
    temporary.replace(site)
