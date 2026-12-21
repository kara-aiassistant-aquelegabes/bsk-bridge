"""Prove the installer writes an .env that carries every setting over.

The installer's file-writing block is exercised in isolation: the test
sources the script's two helper blocks into a sandbox where INSTALL_DIR
points at a temporary directory, so no systemd unit, user or service is
touched, and the written file is then read back.
"""

import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "install-host-service.sh"


def _extract_blocks(text: str) -> tuple[str, str]:
    """Extract the env loader and writer blocks from the installer."""
    loader_start = text.index("load_env_file() {")
    loader_end = text.index('load_env_file "$ENV_FILE"') + len(
        'load_env_file "$ENV_FILE"'
    )
    writer_start = text.index("INSTALLED_ENV=")
    writer_end = text.index('chmod 600 "$INSTALLED_ENV"') + len(
        'chmod 600 "$INSTALLED_ENV"'
    )
    return text[loader_start:loader_end], text[writer_start:writer_end]


class EnvCarryOverTest(unittest.TestCase):
    """Check .env values survive the install rewrite."""

    def setUp(self):  # noqa: N802
        """Create a temporary install and source env."""
        self.dir = Path(tempfile.mkdtemp(prefix="bsk-carry-"))
        self.install_dir = self.dir / "installed"
        self.source_env = self.dir / ".env"
        self.source_env.write_text(
            "BSK_PROXY_TOKEN=" + "t" * 32 + "\n"
            "BSK_PROXY_BSK=/bin/true\n"
            "BSK_PROXY_BROWSER=abc12345\n"
            "BSK_LOG_FILE=/tmp/bsk-audit.log\n"
            "SOMETHING_ELSE=kept\n"
        )

    def build_env(self) -> str:
        """Run the installer's loader and writer in a sandbox."""
        harness = textwrap.dedent(
            f"""
            set -euo pipefail
            INSTALL_DIR="{self.install_dir}"
            SRC_DIR="{REPO}"
            ENV_FILE="{self.source_env}"
            fail() {{ echo "ERROR: $*" >&2; exit 1; }}
            """
        )
        loader, writer = _extract_blocks(SCRIPT.read_text())
        script = f'{harness}\n{loader}\n\nmkdir -p "$INSTALL_DIR"\n{writer}\n'
        proc = subprocess.run(
            ["bash", "-c", script],
            env={
                k: v for k, v in os.environ.items() if not k.startswith("BSK_")
            },
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return (self.install_dir / ".env").read_text()

    def test_every_setting_and_unknown_key_reach_the_installed_file(self):
        """Preserve known settings and unknown keys in .env."""
        written = self.build_env()
        self.assertIn("BSK_PROXY_TOKEN=" + "t" * 32, written)
        self.assertIn("BSK_PROXY_BSK=/bin/true", written)
        self.assertIn("BSK_PROXY_BROWSER=abc12345", written)
        self.assertIn("BSK_LOG_FILE=/tmp/bsk-audit.log", written)
        self.assertIn("SOMETHING_ELSE=kept", written)

    def test_the_file_is_written_with_mode_600(self):
        """Write the installed .env with mode 600."""
        self.build_env()
        mode = (self.install_dir / ".env").stat().st_mode & 0o777
        self.assertEqual(oct(mode), "0o600")

    def test_an_exported_value_overrides_the_file(self):
        """Let an exported value override the source .env."""
        harness_env = {
            **{
                k: v for k, v in os.environ.items() if not k.startswith("BSK_")
            },
            "BSK_PROXY_PORT": "6001",
        }
        harness = textwrap.dedent(
            f"""
            set -euo pipefail
            INSTALL_DIR="{self.install_dir}"
            ENV_FILE="{self.source_env}"
            fail() {{ echo "ERROR: $*" >&2; exit 1; }}
            """
        )
        loader, writer = _extract_blocks(SCRIPT.read_text())
        script = f'{harness}\n{loader}\n\nmkdir -p "$INSTALL_DIR"\n{writer}\n'
        subprocess.run(
            ["bash", "-c", script],
            env=harness_env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        written = (self.install_dir / ".env").read_text()
        self.assertIn("BSK_PROXY_PORT=6001", written)


if __name__ == "__main__":
    unittest.main()
