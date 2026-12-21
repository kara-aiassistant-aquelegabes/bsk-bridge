"""Tests for installing from a filled .env file."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "install-host-service.sh"


def run(args, env=None):
    """Run the installer with the ambient BSK settings removed."""
    # BSK_* from the ambient environment is stripped, so a test that
    # asserts on .env behaviour cannot pass through a leftover export.
    clean = {k: v for k, v in os.environ.items() if not k.startswith("BSK_")}
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        env={**clean, **(env or {})},
        capture_output=True,
        text=True,
        timeout=60,
    )


class InstallFromEnvFileTest(unittest.TestCase):
    """Check the installer reads settings from a filled .env."""

    def setUp(self):  # noqa: N802
        """Create a filled .env for each test."""
        self.dir = Path(tempfile.mkdtemp(prefix="bsk-envfile-"))
        self.env = self.dir / ".env"
        self.env.write_text(
            "BSK_PROXY_TOKEN=" + "t" * 32 + "\n"
            "BSK_PROXY_BSK=/bin/true\n"
            "BSK_PROXY_BIND=127.0.0.1\n"
            "BSK_PROXY_PORT=5299\n"
            "BSK_PROXY_BROWSER=abc12345\n"
            "BSK_LOG_FILE=/tmp/audit.log\n"
        )

    def test_it_reads_the_token_and_the_bsk_path_from_the_file(self):
        """Read the token, bind, port and bsk path from .env."""
        out = run(["--dry-run"], {"BSK_ENV_FILE": str(self.env)})
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("listen      : 127.0.0.1:5299", out.stdout)
        self.assertIn("bsk binary  : /bin/true", out.stdout)

    def test_an_exported_value_still_wins_over_the_file(self):
        """Let an exported value override the file."""
        out = run(
            ["--dry-run"],
            {"BSK_ENV_FILE": str(self.env), "BSK_PROXY_PORT": "6001"},
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn(":6001", out.stdout)

    def test_a_missing_file_with_no_exported_token_fails_clearly(self):
        """Fail clearly when the env file is absent and has no token."""
        out = run(
            ["--dry-run"],
            {"BSK_ENV_FILE": str(self.dir / "absent.env")},
        )
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("BSK_PROXY_TOKEN is required", out.stderr)

    def test_the_example_alone_is_not_a_usable_configuration(self):
        """Fail when only the shipped example is supplied."""
        example = REPO / ".env.example"
        out = run(["--dry-run"], {"BSK_ENV_FILE": str(example)})
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("BSK_PROXY_TOKEN is required", out.stderr)

    def test_a_quoted_value_is_accepted(self):
        """Accept a quoted token in the env file."""
        self.env.write_text(
            f'BSK_PROXY_TOKEN="{"t" * 32}"\nBSK_PROXY_BSK=/bin/true\n'
        )
        out = run(["--dry-run"], {"BSK_ENV_FILE": str(self.env)})
        self.assertEqual(out.returncode, 0, out.stderr)

    def test_a_comment_and_a_blank_line_are_ignored(self):
        """Ignore blank lines and comments in the env file."""
        self.env.write_text(
            "# comment\n\nBSK_PROXY_TOKEN="
            + "t" * 32
            + "\nBSK_PROXY_BSK=/bin/true\n"
        )
        out = run(["--dry-run"], {"BSK_ENV_FILE": str(self.env)})
        self.assertEqual(out.returncode, 0, out.stderr)

    def test_a_crlf_env_file_is_handled(self):
        """Accept an env file copied from Windows with CRLF."""
        self.env.write_bytes(
            (f"BSK_PROXY_TOKEN={'t' * 32}\nBSK_PROXY_BSK=/bin/true\n")
            .replace("\n", "\r\n")
            .encode()
        )
        out = run(["--dry-run"], {"BSK_ENV_FILE": str(self.env)})
        self.assertEqual(out.returncode, 0, out.stderr)


if __name__ == "__main__":
    unittest.main()
