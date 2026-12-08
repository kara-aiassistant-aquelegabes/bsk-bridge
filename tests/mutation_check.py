"""Prove the tests catch regressions: run the suite against a sabotaged copy.

Each mutation removes one behaviour the suite is supposed to protect. A mutation
that survives means the corresponding test proves nothing.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "bsk-pyproxy.py"

MUTATIONS = [
    ("auto-start export removed", 'env["BSK_AUTO_START"] = "0"', 'env.pop("BSK_AUTO_START", None)'),
    ("daemon hint removed", "hint = DAEMON_HINT", "hint = None"),
    ("constant-time compare replaced", "secrets.compare_digest(header[7:], TOKEN)", "header[7:] == TOKEN"),
    ("logs cap removed", 'str(min(int(b.get("lines", 40)), 200))', 'str(int(b.get("lines", 40)))'),
    ("auth check removed", "if not self._authorized():", "if False:"),
]


def run_suite(proxy_source: str) -> tuple[int, str]:
    work = Path(tempfile.mkdtemp(prefix="bsk-mutation-"))
    shutil.copytree(REPO / "tests", work / "tests")
    # The repository-level tests read these files, so the copy needs them too, or
    # the baseline run fails for a missing doc rather than for the mutation.
    for name in ("README.md", "LICENSE", ".gitignore", ".env.example",
                 "install-host-service.sh", "uninstall-host-service.sh",
                 "bsk-client.mjs", "accounts.mjs", "accounts-open.mjs",
                 "bsk-accounts.yml"):
        shutil.copy(REPO / name, work / name)
    shutil.copytree(REPO / "docs", work / "docs")
    (work / "bsk-pyproxy.py").write_text(proxy_source)
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=work,
        capture_output=True,
        text=True,
        timeout=120,
    )
    shutil.rmtree(work, ignore_errors=True)
    return proc.returncode, proc.stderr[-400:]


def main() -> int:
    original = SRC.read_text()
    code, _ = run_suite(original)
    if code != 0:
        print("FAIL: the unmodified suite is not green; fix that before mutating")
        return 1
    print("baseline suite: green")

    survived = []
    for name, old, new in MUTATIONS:
        if old not in original:
            print(f"SKIP {name}: pattern not found, the mutation is stale")
            survived.append(name)
            continue
        code, tail = run_suite(original.replace(old, new))
        if code == 0:
            print(f"SURVIVED {name}: the suite still passes without it")
            survived.append(name)
        else:
            print(f"caught   {name}")

    if survived:
        print(f"\n{len(survived)} mutation(s) survived: {', '.join(survived)}")
        return 1
    print("\nall mutations caught")
    return 0


if __name__ == "__main__":
    sys.exit(main())
