"""Deterministic process and media boundary tests for the distroless runtime."""

import io
import signal
import subprocess
import types
import unittest
from unittest.mock import MagicMock, patch
from babybuddy import container_processes as processes
from babybuddy import container_media as media


@patch.dict(
    processes.os.environ,
    {"CELERY_ENABLED": "false", "VALKEY_URL": "redis://external/0"},
)
class ProcessTests(unittest.TestCase):
    def test_forwards_child_logs_without_reopening_root_owned_descriptors(self):
        output = io.BytesIO()
        with patch.object(
            processes.sys, "stdout", types.SimpleNamespace(buffer=output)
        ):
            processes.forward_logs(io.BytesIO(b"nginx ready\n"))
        self.assertEqual(output.getvalue(), b"nginx ready\n")

    def test_signal_stops_all_services(self):
        children = [MagicMock(), MagicMock(), MagicMock()]
        for child in children:
            child.poll.return_value = None
        handlers = {}
        with (
            patch.object(
                processes.signal,
                "signal",
                side_effect=lambda sig, handler: handlers.update({sig: handler}),
            ),
            patch.object(processes.subprocess, "Popen", side_effect=children) as popen,
            patch.object(
                processes.time,
                "sleep",
                side_effect=lambda delay: handlers[signal.SIGTERM](
                    signal.SIGTERM, None
                ),
            ),
        ):
            processes.serve()
        self.assertEqual(popen.call_count, 3)
        self.assertTrue(
            all(c.kwargs["start_new_session"] for c in popen.call_args_list)
        )
        for child in children:
            child.terminate.assert_called_once()
            child.wait.assert_called_once_with(timeout=5)

    def test_service_failure_stops_peer(self):
        web, worker, nginx = MagicMock(), MagicMock(), MagicMock()
        web.poll.return_value = None
        worker.poll.return_value = 1
        nginx.poll.return_value = None
        with (
            patch.object(processes.signal, "signal"),
            patch.object(
                processes.subprocess, "Popen", side_effect=[web, worker, nginx]
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "service exited"):
                processes.serve()
        web.terminate.assert_called_once()
        worker.terminate.assert_not_called()

    def test_failed_launch_stops_already_started_child(self):
        web = MagicMock()
        web.poll.return_value = None
        with (
            patch.object(processes.signal, "signal"),
            patch.object(
                processes.subprocess, "Popen", side_effect=[web, OSError("launch")]
            ),
        ):
            with self.assertRaises(OSError):
                processes.serve()
        web.terminate.assert_called_once()

    def test_slow_shutdown_kills_process_group(self):
        child = MagicMock()
        child.poll.return_value = None
        child.pid = 123
        child.wait.side_effect = [subprocess.TimeoutExpired("worker", 5), 0]
        with patch.object(processes.os, "killpg") as kill:
            processes.stop([child])
        kill.assert_called_once_with(123, signal.SIGKILL)


class MediaTests(unittest.TestCase):
    def test_nonmedia_request_delegates(self):
        delegate = MagicMock(return_value="next")
        request = types.SimpleNamespace(path_info="/api/v2/session/")
        self.assertEqual(media.MediaFiles(delegate)(request), "next")
        delegate.assert_called_once_with(request)

    def test_media_containment_streaming_and_failures(self):
        request = types.SimpleNamespace(path_info="/media/photo.png")
        with (
            patch.object(
                media, "settings", types.SimpleNamespace(MEDIA_ROOT="/config/media")
            ),
            patch.object(media, "Path") as path,
            patch.object(media, "FileResponse", return_value={}) as response,
            patch.object(media, "HttpResponseNotFound", return_value="missing"),
        ):
            root = path.return_value.resolve.return_value
            target = root.__truediv__.return_value.resolve.return_value
            target.is_relative_to.return_value = True
            target.is_file.return_value = True
            target.name = "photo.png"
            target.open.return_value = io.BytesIO(b"photo")
            result = media.MediaFiles(MagicMock())(request)
            self.assertEqual(result["X-Content-Type-Options"], "nosniff")
            self.assertEqual(response.call_args.kwargs["content_type"], "image/png")
            target.name = "unknown.extension-no-type"
            media.MediaFiles(MagicMock())(request)
            self.assertEqual(
                response.call_args.kwargs["content_type"], "application/octet-stream"
            )
            target.is_relative_to.return_value = False
            self.assertEqual(media.MediaFiles(MagicMock())(request), "missing")
            target.is_relative_to.return_value = True
            target.is_file.return_value = False
            self.assertEqual(media.MediaFiles(MagicMock())(request), "missing")
            target.is_file.return_value = True
            target.open.side_effect = PermissionError()
            self.assertEqual(media.MediaFiles(MagicMock())(request), "missing")
