"""Tests for the host installer: it must refuse to install without its inputs."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "install-host-service.sh"


def run(args, env=None):
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        env={**{k: v for k, v in os.environ.items() if not k.startswith("BSK_")}, **(env or {})},
        capture_output=True,
        text=True,
        timeout=60,
    )


class InstallerTest(unittest.TestCase):
    def test_refuses_without_a_token(self):
        out = run(["--dry-run"])
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("BSK_PROXY_TOKEN is required", out.stderr)

    def test_refuses_a_short_token(self):
        out = run(["--dry-run"], {"BSK_PROXY_TOKEN": "short", "BSK_PROXY_BSK": "/bin/true"})
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("BSK_PROXY_TOKEN is required", out.stderr)

    def test_refuses_without_a_bsk_path(self):
        out = run(["--dry-run"], {"BSK_PROXY_TOKEN": "t" * 32})
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("BSK_PROXY_BSK is required", out.stderr)

    def test_refuses_a_bsk_path_that_is_not_executable(self):
        out = run(
            ["--dry-run"],
            {"BSK_PROXY_TOKEN": "t" * 32, "BSK_PROXY_BSK": "/nonexistent/bsk"},
        )
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("does not point at an executable", out.stderr)

    def test_a_dry_run_with_valid_inputs_succeeds_and_writes_nothing(self):
        before = set(Path("/etc/systemd/system").glob("bsk-bridge.service"))
        out = run(
            ["--dry-run"],
            {
                "BSK_PROXY_TOKEN": "t" * 32,
                "BSK_PROXY_BSK": "/bin/true",
                "BSK_INSTALL_DIR": tempfile.mkdtemp(),
            },
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("dry run: inputs accepted", out.stdout)
        after = set(Path("/etc/systemd/system").glob("bsk-bridge.service"))
        self.assertEqual(before, after, "a dry run installed a unit")

    def test_the_script_has_no_carriage_returns(self):
        # A CRLF copy dies on its first line, before any guard inside it can run.
        raw = SCRIPT.read_bytes()
        self.assertNotIn(b"\r\n", raw, "the script carries CRLF; normalise it with sed")

    def test_an_unknown_argument_is_refused(self):
        out = run(["--force"], {"BSK_PROXY_TOKEN": "t" * 32, "BSK_PROXY_BSK": "/bin/true"})
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("unknown argument", out.stderr)


if __name__ == "__main__":
    unittest.main()
