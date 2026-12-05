"""LinuxServer-compatible initialization and service environment for this fork."""

import logging
import os
from pathlib import Path
import secrets
import subprocess
import sys
from babybuddy.container_nginx import configure_nginx

logger = logging.getLogger(__name__)


def configure_environment(config=Path("/config")):
    """Preserve the persistent key while selecting this fork's release settings."""
    secret = os.environ.get("SECRET_KEY")
    if not secret:
        key_path = config / ".secretkey"
        try:
            secret = key_path.read_text().strip()
        except FileNotFoundError:
            config.mkdir(parents=True, exist_ok=True)
            secret = secrets.token_urlsafe(64)
            descriptor = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "w") as key_file:
                key_file.write(secret)
        if not secret or "\n" in secret or "\r" in secret:
            raise ValueError("The persistent /config/.secretkey is empty or malformed.")
    os.environ["SECRET_KEY"] = secret
    os.environ["DJANGO_SETTINGS_MODULE"] = "babybuddy.settings.container"
    os.environ["ALLOWED_HOSTS"] = os.environ.get("ALLOWED_HOSTS") or "*"
    os.environ["TIME_ZONE"] = os.environ.get("TIME_ZONE") or os.environ.get("TZ", "UTC")


def initialize_permissions(config=Path("/config")):
    """Prepare the legacy volume, then permanently drop bootstrap privileges."""
    uid, gid = int(os.environ.get("PUID", "911")), int(os.environ.get("PGID", "911"))
    if uid < 1 or gid < 1:
        raise ValueError("PUID and PGID must be positive non-root IDs.")
    for directory in ("data", "media", "static", "valkey", "reports"):
        (config / directory).mkdir(parents=True, exist_ok=True)
    if os.geteuid() == 0:
        os.chown(config, uid, gid)
        for parent, directories, files in os.walk(config, followlinks=False):
            for name in directories + files:
                os.chown(Path(parent, name), uid, gid, follow_symlinks=False)
        os.setgroups([])
        os.setgid(gid)
        os.setuid(uid)
    elif (os.geteuid(), os.getegid()) != (uid, gid):
        raise PermissionError("Container user must match PUID and PGID.")


def main():
    logging.basicConfig(level=logging.INFO)
    configure_environment()
    configure_nginx()
    initialize_permissions()
    try:
        subprocess.run(
            ["/usr/sbin/nginx", "-t", "-c", "/app/nginx/nginx.conf"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    except subprocess.CalledProcessError as error:
        logger.error(
            "nginx_configuration_failed: %s",
            (error.stdout or b"").decode(errors="replace"),
        )
        raise
    for command, options in (
        ("migrate", ["--noinput"]),
        ("createcachetable", []),
        ("collectstatic", ["--noinput"]),
    ):
        logger.info("container_initialization", extra={"command": command})
        subprocess.run(
            [
                sys.executable,
                "manage.py",
                command,
                *options,
            ],
            check=True,
        )
    from babybuddy.container_processes import serve

    serve()


if __name__ == "__main__":
    main()
