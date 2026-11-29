"""Initialize persistent Django state before starting the release services."""

import logging
import os
import subprocess

logger = logging.getLogger(__name__)


def main():
    logging.basicConfig(level=logging.INFO)
    for command, options in (
        ("migrate", ["--noinput"]),
        ("createcachetable", []),
        ("collectstatic", ["--noinput"]),
    ):
        logger.info("container_initialization", extra={"command": command})
        subprocess.run(
            ["uv", "run", "--no-project", "python", "manage.py", command, *options],
            check=True,
        )
    os.execvp(
        "supervisord", ["supervisord", "-c", "/app/deploy/release/supervisord.conf"]
    )


if __name__ == "__main__":
    main()
