"""Prove the suite catches regressions in a sabotaged copy.

Each mutation removes one behaviour the suite is supposed to protect. A
mutation that survives means the corresponding test proves nothing.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

MUTATIONS = [
    (
        "auto-start export removed",
        "bsk_bridge/runner.py",
        'env["BSK_AUTO_START"] = "0"',
        'env.pop("BSK_AUTO_START", None)',
    ),
    (
        "daemon hint removed",
        "bsk_bridge/runner.py",
        "hint = DAEMON_HINT",
        "hint = None",
    ),
    (
        "constant-time compare replaced",
        "bsk_bridge/server.py",
        "return secrets.compare_digest(header[7:], token)",
        "return header[7:] == token",
    ),
    (
        "logs cap removed",
        "bsk_bridge/commands_core.py",
        "lines = min(int(cast(int | str, raw)), 200)",
        "lines = int(cast(int | str, raw))",
    ),
    (
        "auth check removed",
        "bsk_bridge/server.py",
        "if not self._authorized():",
        "if False:",
    ),
    (
        "tab ownership check removed",
        "bsk_bridge/server.py",
        "if tab not in owned:",
        "if False:",
    ),
    (
        "tab ownership preflight skipped",
        "bsk_bridge/server.py",
        "if command not in TAB_TARGETED_COMMANDS:",
        "if True:",
    ),
]

_ROOT_FILES = (
    "README.md",
    "LICENSE",
    ".gitignore",
    ".env.example",
    "config.json",
    "AGENTS.md",
    "install-host-service.sh",
    "uninstall-host-service.sh",
    "bsk-client.mjs",
    "accounts.mjs",
    "accounts-open.mjs",
    "bsk-accounts.yml",
    "bsk-pyproxy.py",
)


def _copy_repo(work: Path) -> None:
    """Copy the source and fixtures the suite reads into one tree."""
    shutil.copytree(REPO / "tests", work / "tests")
    shutil.copytree(REPO / "bsk_bridge", work / "bsk_bridge")
    shutil.copytree(REPO / "docs", work / "docs")
    for name in _ROOT_FILES:
        source = REPO / name
        if source.exists():
            shutil.copy(source, work / name)


def run_suite(
    target: str | None = None,
    source: str | None = None,
) -> tuple[int, str]:
    """Run the suite in a fresh copy, optionally with a mutation."""
    work = Path(tempfile.mkdtemp(prefix="bsk-mutation-"))
    _copy_repo(work)
    if target is not None and source is not None:
        (work / target).write_text(source)
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-t",
            ".",
        ],
        cwd=work,
        capture_output=True,
        text=True,
        timeout=120,
    )
    shutil.rmtree(work, ignore_errors=True)
    return proc.returncode, proc.stderr[-400:]


def main() -> int:
    """Run the baseline and every mutation, reporting survivors."""
    code, _ = run_suite()
    if code != 0:
        print("FAIL: the unmodified suite is not green; fix that first")
        return 1
    print("baseline suite: green")

    survived = []
    for name, path, old, new in MUTATIONS:
        original = (REPO / path).read_text()
        if old not in original:
            print(f"SKIP {name}: pattern not found, mutation is stale")
            survived.append(name)
            continue
        mutated = original.replace(old, new)
        code, _ = run_suite(path, mutated)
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
