"""Supervise Python services without shell tools in the distroless runtime."""

import logging
import os
import signal
import subprocess
import sys
import time

logger = logging.getLogger(__name__)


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
            "babybuddy.container_wsgi:application",
            "--bind",
            "0.0.0.0:8000",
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
    ]
    processes = []
    try:
        for command in commands:
            processes.append(subprocess.Popen(command, start_new_session=True))
        while not stopping:
            if any(process.poll() is not None for process in processes):
                raise RuntimeError("A container service exited; restart the container.")
            time.sleep(0.5)
    finally:
        stop(processes)
