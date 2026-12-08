"""Prove the installer writes an .env that carries every setting over.

The installer's file-writing block is exercised in isolation: the test sources the
script's two helper blocks into a sandbox where INSTALL_DIR points at a temporary
directory, so no systemd unit, user or service is touched, and the written file is
then read back.
"""

import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "install-host-service.sh"


class EnvCarryOverTest(unittest.TestCase):
    def setUp(self):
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
        """Run the script's loader and writer in a sandbox and return the .env."""
        harness = textwrap.dedent(
            f"""
            set -euo pipefail
            INSTALL_DIR="{self.install_dir}"
            SRC_DIR="{REPO}"
            ENV_FILE="{self.source_env}"
            fail() {{ echo "ERROR: $*" >&2; exit 1; }}
            """
        )
        # Take the loader and the writer verbatim out of the installer.
        text = SCRIPT.read_text()
        loader = text[text.index("load_env_file() {"):text.index("load_env_file \"$ENV_FILE\"") + len('load_env_file "$ENV_FILE"')]
        writer_start = text.index("INSTALLED_ENV=")
        writer_end = text.index("chmod 600 \"$INSTALLED_ENV\"") + len('chmod 600 "$INSTALLED_ENV"')
        writer = text[writer_start:writer_end]
        script = f"{harness}\n{loader}\n\nmkdir -p \"$INSTALL_DIR\"\n{writer}\n"
        proc = subprocess.run(
            ["bash", "-c", script],
            env={**{k: v for k, v in os.environ.items() if not k.startswith("BSK_")}},
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return (self.install_dir / ".env").read_text()

    def test_every_setting_and_unknown_key_reach_the_installed_file(self):
        written = self.build_env()
        self.assertIn("BSK_PROXY_TOKEN=" + "t" * 32, written)
        self.assertIn("BSK_PROXY_BSK=/bin/true", written)
        self.assertIn("BSK_PROXY_BROWSER=abc12345", written)
        self.assertIn("BSK_LOG_FILE=/tmp/bsk-audit.log", written)
        self.assertIn("SOMETHING_ELSE=kept", written)

    def test_the_file_is_written_with_mode_600(self):
        self.build_env()
        mode = (self.install_dir / ".env").stat().st_mode & 0o777
        self.assertEqual(oct(mode), "0o600")

    def test_an_exported_value_overrides_the_file(self):
        harness_env = {**{k: v for k, v in os.environ.items() if not k.startswith("BSK_")},
                       "BSK_PROXY_PORT": "6001"}
        harness = textwrap.dedent(
            f"""
            set -euo pipefail
            INSTALL_DIR="{self.install_dir}"
            ENV_FILE="{self.source_env}"
            fail() {{ echo "ERROR: $*" >&2; exit 1; }}
            """
        )
        text = SCRIPT.read_text()
        loader = text[text.index("load_env_file() {"):text.index("load_env_file \"$ENV_FILE\"") + len('load_env_file "$ENV_FILE"')]
        writer_start = text.index("INSTALLED_ENV=")
        writer_end = text.index("chmod 600 \"$INSTALLED_ENV\"") + len('chmod 600 "$INSTALLED_ENV"')
        script = f"{harness}\n{loader}\n\nmkdir -p \"$INSTALL_DIR\"\n{text[writer_start:writer_end]}\n"
        subprocess.run(["bash", "-c", script], env=harness_env, capture_output=True, text=True, timeout=60)
        written = (self.install_dir / ".env").read_text()
        self.assertIn("BSK_PROXY_PORT=6001", written)


if __name__ == "__main__":
    unittest.main()
