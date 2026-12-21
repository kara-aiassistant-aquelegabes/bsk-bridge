"""Prove the .env.example guard fires on a real value.

Writes a temporary copy of the repository's example with a deployment
value in it, runs the guard against that copy, and reports whether it
was caught. The real example is never touched.
"""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GUARD = REPO / "tests" / "test_env_example.py"

PROBES = [
    ("BSK_PROXY_BROWSER", "3eeb01e9", "a browser instance id"),
    (
        "BSK_PROXY_BSK",
        "/mnt/c/Users/someone/.local/bin/bsk.exe",
        "a host path",
    ),
    ("BSK_PROXY_TOKEN", "a" * 32, "a token"),
    ("BSK_PROXY_BIND", "0.0.0.0", "a widened bind address"),
]


def _copy_source(work: Path) -> None:
    """Copy the files the guard needs into the temporary tree."""
    shutil.copytree(REPO / "tests", work / "tests")
    shutil.copytree(REPO / "bsk_bridge", work / "bsk_bridge")
    shutil.copy(REPO / "config.json", work / "config.json")
    shutil.copy(REPO / ".gitignore", work / ".gitignore")


def run_guard(work: Path) -> int:
    """Run the example guard inside one temporary tree."""
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "tests.test_env_example"],
        cwd=work,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return proc.returncode


def main() -> int:
    """Run every probe and report any that survived."""
    original = (REPO / ".env.example").read_text()
    survived = []

    for key, value, label in PROBES:
        work = Path(tempfile.mkdtemp(prefix="env-probe-"))
        _copy_source(work)
        probe = re.sub(
            rf"^{key}=.*$",
            f"{key}={value}",
            original,
            flags=re.MULTILINE,
        )
        (work / ".env.example").write_text(probe)

        if run_guard(work) == 0:
            print(f"SURVIVED {label}: the guard still passed")
            survived.append(label)
        else:
            print(f"caught   {label}")
        shutil.rmtree(work, ignore_errors=True)

    if survived:
        print(f"\n{len(survived)} probe(s) survived: {', '.join(survived)}")
        return 1
    print("\nall probes caught")
    return 0


if __name__ == "__main__":
    sys.exit(main())
