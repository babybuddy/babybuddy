"""Execute the release shell against a fake curl, never a deployment server."""

import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase


class CurlDeployTests(TestCase):
    def test_url_validation_transport_and_http_outcomes(self):
        script = Path(__file__).resolve().parents[2] / "deploy/release/trigger.sh"
        with TemporaryDirectory() as folder:
            root = Path(folder)
            fake = root / "curl"
            fake.write_text(
                '#!/bin/bash\ncat > "$CAPTURE"\nprintf "%s" "$FAKE_STATUS"\nexit "$FAKE_EXIT"\n'
            )
            fake.chmod(0o755)
            env = {
                **os.environ,
                "PATH": f"{folder}:/usr/bin:/bin",
                "CAPTURE": str(root / "request"),
                "FAKE_STATUS": "204",
                "FAKE_EXIT": "0",
            }
            trace = root / "trace"
            instrumentation = root / "instrumentation"
            instrumentation.write_text(
                'set -T\ntrap \'printf "%s:%s\\n" "${BASH_SOURCE[0]}" "$LINENO" >> "$TRACE"\' DEBUG\n'
            )
            env.update(BASH_ENV=str(instrumentation), TRACE=str(trace))
            cases = [
                ("", "204", "0", 1),
                ("http://example.test/secret", "204", "0", 1),
                ("https:///secret", "204", "0", 1),
                ("https://user@example.test/secret", "204", "0", 1),
                ("https://example.test/a\nb", "204", "0", 1),
                ('https://example.test/"secret', "204", "0", 1),
                ("https://example.test/secret", "204", "0", 0),
                ("https://example.test/secret", "302", "0", 1),
                ("https://example.test/secret", "503", "0", 1),
                ("https://example.test/secret", "000", "60", 1),
            ]
            for url, status, exit_code, expected in cases:
                result = subprocess.run(
                    ["bash", str(script)],
                    env={
                        **env,
                        "EASYPANEL_DEPLOY_WEBHOOK": url,
                        "FAKE_STATUS": status,
                        "FAKE_EXIT": exit_code,
                    },
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertNotIn("secret", result.stdout + result.stderr)
            self.assertEqual(
                (root / "request").read_text(), 'url = "https://example.test/secret"\n'
            )
            lines = {
                int(line.rsplit(":", 1)[1])
                for line in trace.read_text().splitlines()
                if line.startswith(str(script) + ":")
            }
            executable = {3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 18, 19, 20, 22}
            self.assertTrue(executable <= lines, executable - lines)
