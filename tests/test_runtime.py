"""Tests for how the proxy reports a bsk failure, driven by a fake binary."""

import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_proxy import ProxyServer  # noqa: E402


def make_fake(script: str) -> Path:
    """Write an executable shell script and return its path."""
    fd, name = tempfile.mkstemp(prefix="fake-bsk-", suffix=".sh")
    os.write(fd, script.encode())
    os.close(fd)
    path = Path(name)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


class DaemonDiagnosisTest(unittest.TestCase):
    def test_breakaway_error_carries_a_hint(self):
        fake = make_fake(
            "#!/bin/sh\n"
            "echo 'cannot start an independent Windows daemon; os error 5' >&2\n"
            "exit 2\n"
        )
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}, fake_bsk=fake) as srv:
            code, body = srv.post_json({"command": "status"})
            self.assertEqual(code, 200)
            self.assertFalse(body["ok"])
            self.assertIn("start it on the host", body["hint"].lower())

    def test_a_plain_failure_carries_no_hint(self):
        fake = make_fake("#!/bin/sh\necho 'no online browser matches' >&2\nexit 1\n")
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}, fake_bsk=fake) as srv:
            _, body = srv.post_json({"command": "status"})
            self.assertFalse(body["ok"])
            self.assertNotIn("hint", body)
            self.assertEqual(body["code"], 1)

    def test_success_passes_stdout_through(self):
        fake = make_fake("#!/bin/sh\necho 'daemon version 1.0'\n")
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}, fake_bsk=fake) as srv:
            _, body = srv.post_json({"command": "status"})
            self.assertTrue(body["ok"])
            self.assertIn("daemon version", body["stdout"])

    def test_the_child_never_gets_auto_start(self):
        # The fake prints its own environment, so the test proves the proxy
        # exports BSK_AUTO_START=0 rather than trusting the source.
        fake = make_fake("#!/bin/sh\necho \"auto=${BSK_AUTO_START:-unset}\"\n")
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}, fake_bsk=fake) as srv:
            _, body = srv.post_json({"command": "status"})
            self.assertIn("auto=0", body["stdout"])

    def test_a_missing_binary_is_reported_not_raised(self):
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24}, fake_bsk=Path("/nonexistent/bsk-binary")
        ) as srv:
            _, body = srv.post_json({"command": "status"})
            self.assertFalse(body["ok"])
            self.assertIn("not found", body["error"])

    def test_unknown_command_returns_400_and_never_runs_the_binary(self):
        marker = Path(tempfile.mkdtemp()) / "invoked"
        fake = make_fake(f"#!/bin/sh\ntouch {marker}\n")
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}, fake_bsk=fake) as srv:
            code, body = srv.post_json({"command": "rm -rf /"})
            self.assertEqual(code, 400)
            self.assertIn("unknown command", body["error"])
            self.assertFalse(marker.exists(), "the fake binary ran for a refused command")


if __name__ == "__main__":
    unittest.main()
