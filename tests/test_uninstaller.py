"""Tests for the uninstaller: remove only what the installer made."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "uninstall-host-service.sh"


def run(args, env=None, script=SCRIPT):
    """Run the uninstaller with the ambient BSK settings removed."""
    return subprocess.run(
        ["bash", str(script), *args],
        env={
            **{
                k: v for k, v in os.environ.items() if not k.startswith("BSK_")
            },
            **(env or {}),
        },
        capture_output=True,
        text=True,
        timeout=60,
    )


class UninstallerTest(unittest.TestCase):
    """Check the uninstaller guards and dry-run plans."""

    def test_the_script_exists_and_is_ported(self):
        """Require the script and Unix line endings."""
        self.assertTrue(
            SCRIPT.exists(),
            "uninstall-host-service.sh is missing",
        )
        self.assertNotIn(
            b"\r\n",
            SCRIPT.read_bytes(),
            "the script carries CRLF",
        )

    def test_a_dry_run_lists_what_it_would_remove_and_touches_nothing(self):
        """Print a removal plan without deleting anything."""
        install_dir = tempfile.mkdtemp(prefix="bsk-uninstall-")
        marker = Path(install_dir) / "bsk-pyproxy.py"
        marker.write_text("# marker\n")
        out = run(["--dry-run"], {"BSK_INSTALL_DIR": install_dir})
        self.assertEqual(out.returncode, 0, out.stderr)
        # Either it found a unit to stop or it says there is none; both
        # are a valid plan, and the test checks that a plan was printed.
        self.assertRegex(
            out.stdout,
            r"would stop and disable|no unit installed named",
        )
        self.assertIn("would remove", out.stdout)
        self.assertIn(install_dir, out.stdout)
        self.assertTrue(marker.exists(), "a dry run deleted a file")

    def test_it_refuses_a_directory_that_does_not_look_like_an_install(self):
        """Refuse a directory that lacks the bridge launcher."""
        home = tempfile.mkdtemp(prefix="not-an-install-")
        (Path(home) / "important.txt").write_text("keep me\n")
        out = run(["--dry-run"], {"BSK_INSTALL_DIR": home})
        self.assertNotEqual(out.returncode, 0)
        self.assertIn(
            "does not look like a bsk-bridge install",
            out.stderr,
        )
        self.assertTrue((Path(home) / "important.txt").exists())

    def test_it_refuses_a_dangerous_directory(self):
        """Refuse the obvious dangerous install directories."""
        for path in ("/", "/usr", "/root", "/home"):
            with self.subTest(path=path):
                out = run(["--dry-run"], {"BSK_INSTALL_DIR": path})
                self.assertNotEqual(out.returncode, 0)
                self.assertIn("refusing", out.stderr.lower())

    def test_an_unknown_argument_is_refused(self):
        """Refuse an unknown uninstaller argument."""
        out = run(
            ["--force"],
            {"BSK_INSTALL_DIR": tempfile.mkdtemp()},
        )
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("unknown argument", out.stderr)

    def test_keep_files_skips_the_removal(self):
        """Skip file removal when --keep-files is given."""
        install_dir = tempfile.mkdtemp(prefix="bsk-uninstall-keep-")
        (Path(install_dir) / "bsk-pyproxy.py").write_text("# marker\n")
        out = run(
            ["--dry-run", "--keep-files"],
            {"BSK_INSTALL_DIR": install_dir},
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertNotIn("would remove", out.stdout)


if __name__ == "__main__":
    unittest.main()
