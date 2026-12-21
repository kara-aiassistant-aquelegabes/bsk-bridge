"""Run one allowlisted bsk child and normalise its reply."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from collections.abc import Mapping, Sequence

from .config import Limits, RuntimeConfig

Reply = dict[str, object]

DAEMON_HINT = (
    "The bsk daemon is not reachable. Start it on the host in a context that "
    "outlives client calls: a normal terminal on the desktop, not a process "
    "inside a job object or service sandbox. Then confirm with `bsk status`. "
    "This proxy runs with BSK_AUTO_START=0 and never spawns a daemon."
)


def _decode_limited(raw: bytes, limit: int) -> tuple[str, bool]:
    """Decode child output with a hard cap."""
    truncated = len(raw) > limit
    text = raw[:limit].decode("utf-8", "replace").strip()
    return text, truncated


def _apply_bsk_error(parsed: Mapping[str, object], result: Reply) -> None:
    """Copy bsk's structured error fields into the proxy reply."""
    code = parsed.get("code")
    message = parsed.get("message")
    if not (isinstance(code, str) and isinstance(message, str)):
        return
    result["bskError"] = parsed
    result["errorCode"] = code
    result["message"] = message
    hint = parsed.get("hint")
    if hint:
        result["hint"] = hint
    if "data" in parsed:
        data = parsed["data"]
        result["details"] = data
        if isinstance(data, Mapping):
            if "effect_state" in data:
                result["effectState"] = data["effect_state"]
            if "dispatched" in data:
                result["dispatched"] = data["dispatched"]


TAB_AGENT_SCOPE: str = "agent"


def tab_check_args(session_id: str) -> list[str]:
    """Build the agent-scoped tab list used as ownership preflight."""
    return [
        "tab",
        "list",
        "--session",
        session_id,
        "--scope",
        TAB_AGENT_SCOPE,
        "--json",
    ]


def owned_tab_ids(reply: Mapping[str, object]) -> set[int] | None:
    """Return the agent-owned tab ids from a tab list reply.

    Return None when the output was truncated or does not match the
    expected {"tabs":[{"tab_id":N,"scope":"agent"}]} shape, so the
    caller fails closed instead of guessing ownership.
    """
    if reply.get("stdoutTruncated"):
        return None
    stdout = reply.get("stdout")
    if not isinstance(stdout, str):
        return None
    try:
        parsed: object = json.loads(stdout)
    except (TypeError, ValueError):
        return None
    if not isinstance(parsed, dict):
        return None
    tabs = parsed.get("tabs")
    if not isinstance(tabs, list):
        return None
    owned: set[int] = set()
    for entry in tabs:
        if not isinstance(entry, dict):
            return None
        tab = entry.get("tab_id")
        scope = entry.get("scope")
        if isinstance(tab, bool) or not isinstance(tab, int):
            return None
        if not isinstance(scope, str):
            return None
        if scope == TAB_AGENT_SCOPE:
            owned.add(tab)
    return owned


class BskRunner:
    """Serialize child-process limits and run one bsk call at a time."""

    def __init__(self, config: RuntimeConfig) -> None:
        """Store the runtime configuration and start the counters."""
        self._config = config
        self._lock = threading.Lock()
        self._active = 0

    @property
    def bsk_cmd(self) -> str:
        """Return the configured bsk executable path."""
        return self._config.bsk_cmd

    @property
    def limits(self) -> Limits:
        """Return the fixed request, timeout and output limits."""
        return self._config.limits

    def run(self, args: Sequence[str]) -> Reply:
        """Run bsk once. Return the reply payload; never raise."""
        limits = self._config.limits
        with self._lock:
            if self._active >= limits.max_concurrent:
                return {
                    "ok": False,
                    "error": "too many concurrent calls",
                    "errorCode": "too_many_concurrent",
                    "retryable": True,
                    "durationMs": 0,
                }
            self._active += 1
        try:
            return self._execute(args)
        finally:
            with self._lock:
                self._active -= 1

    def _execute(self, args: Sequence[str]) -> Reply:
        """Start the child, capture output and build the reply."""
        started = time.time()
        limits = self._config.limits
        env = dict(os.environ)
        # A client must never detach a daemon it cannot create: on
        # Windows the WSL interop job object refuses with os error 5.
        env["BSK_AUTO_START"] = "0"
        if self._config.bsk_home:
            env["BSK_HOME"] = self._config.bsk_home
        if not self._config.bsk_cmd:
            return {
                "ok": False,
                "error": "BSK_PROXY_BSK is not configured",
                "errorCode": "bsk_unavailable",
                "durationMs": 0,
            }
        try:
            proc = subprocess.run(
                [self._config.bsk_cmd, *args],
                capture_output=True,
                timeout=limits.exec_timeout_seconds,
                env=env,
            )
        except FileNotFoundError:
            return {
                "ok": False,
                "error": f"bsk executable not found: {self._config.bsk_cmd}",
                "errorCode": "bsk_unavailable",
                "durationMs": 0,
            }
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "error": (
                    "bsk command timed out after "
                    f"{limits.exec_timeout_seconds}s"
                ),
                "errorCode": "bridge_timeout",
                "durationMs": int((time.time() - started) * 1000),
            }
        except OSError as exc:
            return {
                "ok": False,
                "error": str(exc),
                "errorCode": "bsk_unavailable",
                "durationMs": 0,
            }

        elapsed = int((time.time() - started) * 1000)
        out, stdout_truncated = _decode_limited(
            proc.stdout, limits.max_stdout_bytes
        )
        err, stderr_truncated = _decode_limited(
            proc.stderr, limits.max_stderr_bytes
        )
        truncated = self._truncation_flags(stdout_truncated, stderr_truncated)
        if proc.returncode == 0:
            return {
                "ok": True,
                "stdout": out,
                "stderr": err,
                "durationMs": elapsed,
                **truncated,
            }
        hint = None
        if (
            "does not allow breakaway" in err
            or "os error 5" in err
            or "Acesso negado" in err
        ):
            hint = DAEMON_HINT
        result: Reply = {
            "ok": False,
            "stdout": out,
            "error": err or f"exit code {proc.returncode}",
            "code": proc.returncode,
            "durationMs": elapsed,
        }
        if hint:
            result["hint"] = hint
        if not stdout_truncated:
            try:
                parsed: object = json.loads(out)
            except (TypeError, ValueError):
                parsed = None
            if isinstance(parsed, dict):
                _apply_bsk_error(parsed, result)
        if "errorCode" not in result:
            result["errorCode"] = "bsk_failed"
        if "message" not in result:
            result["message"] = result["error"]
        result.update(truncated)
        return result

    def _truncation_flags(
        self,
        stdout_truncated: bool,
        stderr_truncated: bool,
    ) -> dict[str, object]:
        """Return the truncation markers that apply to this reply."""
        truncated: dict[str, object] = {}
        if stdout_truncated:
            truncated["stdoutTruncated"] = True
        if stderr_truncated:
            truncated["stderrTruncated"] = True
        return truncated

    def audit(self, entry: Mapping[str, object]) -> None:
        """Append one JSON line to the audit log when configured."""
        log_file = self._config.log_file
        if log_file is None:
            return
        try:
            log_file.parent.mkdir(parents=True, exist_ok=True)
            with log_file.open("a", encoding="utf-8") as handle:
                handle.write(
                    f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} "
                    f"{json.dumps(entry)}\n"
                )
        except OSError as exc:
            sys.stderr.write(f"audit log write failed: {exc}\n")
