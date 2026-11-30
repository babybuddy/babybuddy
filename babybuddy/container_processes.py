"""Supervise Python services without shell tools in the distroless runtime."""

import logging
import os
import signal
import subprocess
import sys
import time
import threading
from babybuddy.task_config import task_settings

logger = logging.getLogger(__name__)


def forward_logs(stream):
    """Drain child-owned pipes to the container's inherited output descriptor."""
    with stream:
        for line in stream:
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()


def stop(processes):
    for process in processes:
        if process.poll() is None:
            process.terminate()
    for process in processes:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def serve():
    stopping = False

    def shutdown(signum, frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    commands = [
        [
            sys.executable,
            "-m",
            "gunicorn",
            "babybuddy.wsgi:application",
            "--bind",
            "127.0.0.1:3000",
            "--workers",
            "2",
            "--threads",
            "4",
            "--worker-class",
            "gthread",
            "--access-logfile",
            "-",
        ],
        [sys.executable, "manage.py", "process_countdowns"],
        ["/usr/sbin/nginx", "-c", "/app/nginx/nginx.conf", "-g", "daemon off;"],
    ]
    config = task_settings(os.environ)
    if config["VALKEY_INTERNAL"]:
        commands.insert(
            0,
            [
                "/usr/bin/valkey-server",
                "--bind",
                "127.0.0.1",
                "--port",
                "6379",
                "--dir",
                "/config/valkey",
                "--appendonly",
                "yes",
                "--appendfsync",
                "everysec",
                "--save",
                "",
                "--maxmemory-policy",
                "noeviction",
                "--daemonize",
                "no",
            ],
        )
    if config["CELERY_ENABLED"]:
        commands.extend(
            [
                [
                    sys.executable,
                    "-m",
                    "celery",
                    "-A",
                    "babybuddy.celery:app",
                    "worker",
                    "--loglevel=INFO",
                    "--concurrency=1",
                    "--without-gossip",
                    "--without-mingle",
                ],
                [sys.executable, "manage.py", "process_pdf_reports"],
            ]
        )
    processes = []
    readers = []
    try:
        for command in commands:
            process = subprocess.Popen(
                command,
                start_new_session=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            processes.append(process)
            reader = threading.Thread(
                target=forward_logs, args=(process.stdout,), daemon=True
            )
            readers.append(reader)
            reader.start()
        while not stopping:
            if any(process.poll() is not None for process in processes):
                raise RuntimeError("A container service exited; restart the container.")
            time.sleep(0.5)
    finally:
        stop(processes)
        for reader in readers:
            reader.join(timeout=1)
