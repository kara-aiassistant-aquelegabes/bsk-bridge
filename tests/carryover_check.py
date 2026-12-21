"""Prove the carry-over tests fail when the carry-over code is removed.

Copies the installer without its preservation loop into a sandbox and
runs the carry-over suite against it. A removal must turn the suite red,
or the test was measuring nothing.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "install-host-service.sh"


def main() -> int:
    """Run the suite against the sabotaged installer."""
    text = SCRIPT.read_text()
    start = text.index("# Anything else the operator had")
    end = text.index('chmod 600 "$INSTALLED_ENV"')
    broken = text[:start] + text[end:]

    work = Path(tempfile.mkdtemp(prefix="sabotage-carry-"))
    shutil.copytree(REPO / "tests", work / "tests")
    (work / "install-host-service.sh").write_text(broken)

    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "tests.test_install_carryover"],
        cwd=work,
        capture_output=True,
        text=True,
        timeout=120,
    )
    shutil.rmtree(work, ignore_errors=True)

    if proc.returncode == 0:
        print("SURVIVED: removing the preservation loop still passes suite")
        return 1
    print("caught: without the preservation loop the carry-over suite fails")
    for line in proc.stderr.splitlines():
        if "AssertionError" in line:
            print("  " + line.strip()[:120])
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
