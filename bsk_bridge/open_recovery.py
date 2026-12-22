"""Bounded recovery for an open that created its session."""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping, Sequence

from .runner import BskRunner
from .validation import optional_flagless, optional_sid

OBSERVATION_MARKER: str = (
    "observation document identity changed or could not be verified; "
    "observe again"
)
RECOVERED_WARNING: str = (
    "open reported an observation failure; the session was recovered "
    "with cooperate sync"
)
RECOVERY_FAILED_WARNING: str = (
    "open reported an observation failure and the recovery sync failed; "
    "inspect the session before retrying open"
)


def _strings_in(value: object) -> Iterator[str]:
    """Yield every string held by one reply field, at any depth."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for key, item in value.items():
            if isinstance(key, str):
                yield key
            yield from _strings_in(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings_in(item)


def _has_observation_marker(reply: Mapping[str, object]) -> bool:
    """Report whether a failed open carries the observation marker."""
    fields = (
        reply.get("error"),
        reply.get("message"),
        reply.get("details"),
        reply.get("bskError"),
    )
    for field in fields:
        for text in _strings_in(field):
            if OBSERVATION_MARKER in text:
                return True
    return False


def _parse_sessions(
    reply: Mapping[str, object],
) -> dict[str, str | None] | None:
    """Parse a session list reply into session_id to browser id.

    Return None on a failed call, capped output, malformed JSON or an
    entry outside the expected session_id and browser_instance_id shape,
    so the caller fails closed instead of guessing a session.
    """
    if not reply.get("ok") or reply.get("stdoutTruncated"):
        return None
    stdout = reply.get("stdout")
    if not isinstance(stdout, str):
        return None
    try:
        parsed: object = json.loads(stdout)
    except (TypeError, ValueError):
        return None
    if not isinstance(parsed, list):
        return None
    sessions: dict[str, str | None] = {}
    for entry in parsed:
        if not isinstance(entry, dict):
            return None
        session_id = entry.get("session_id")
        if not isinstance(session_id, str) or not session_id:
            return None
        browser_id: str | None = None
        if "browser_instance_id" in entry:
            raw_browser = entry["browser_instance_id"]
            if not isinstance(raw_browser, str):
                return None
            browser_id = raw_browser
        sessions[session_id] = browser_id
    return sessions


def _new_session_id(
    snapshot: dict[str, str | None],
    current: dict[str, str | None],
    browser: str | None,
) -> str | None:
    """Return the one session absent from the snapshot, or None.

    Fail closed when zero or more than one session is new, or when a
    browser filter is set and the new session uses another browser.
    """
    candidates = [
        session_id
        for session_id, browser_id in current.items()
        if session_id not in snapshot
        and (browser is None or browser_id == browser)
    ]
    if len(candidates) != 1:
        return None
    return candidates[0]


def _recovery_sync_args(
    body: Mapping[str, object],
    session_id: str,
) -> list[str]:
    """Build the one cooperate sync used to recover a session."""
    args = ["cooperate", "sync"]
    if body.get("json"):
        args.append("--json")
    args += ["--session", session_id]
    if body.get("compact"):
        args.append("--compact")
    return args


def _duration_ms(reply: Mapping[str, object]) -> int:
    """Return a reply duration in milliseconds, or zero when absent."""
    value = reply.get("durationMs")
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value


def _session_snapshot(
    runner: BskRunner,
) -> dict[str, str | None] | None:
    """Read the sessions before open, or None when unreadable."""
    reply = runner.run(["session", "list", "--json"])
    return _parse_sessions(reply)


def run_open_with_recovery(
    body: Mapping[str, object],
    argv: Sequence[str],
    runner: BskRunner,
) -> dict[str, object]:
    """Run open and recover one created session after the marker."""
    explicit_sid = optional_sid(body)
    snapshot: dict[str, str | None] | None = None
    if explicit_sid is None:
        snapshot = _session_snapshot(runner)
    result = runner.run(argv)
    if result.get("ok") or not _has_observation_marker(result):
        return result
    session_id = explicit_sid
    created = False
    if session_id is None:
        if snapshot is None:
            return result
        current = _session_snapshot(runner)
        if current is None:
            return result
        browser = optional_flagless(body, "browser", limit=128)
        session_id = _new_session_id(snapshot, current, browser)
        if session_id is None:
            return result
        created = True
    sync_result = runner.run(_recovery_sync_args(body, session_id))
    if sync_result.get("ok"):
        return {
            **sync_result,
            "sessionId": session_id,
            "recovered": True,
            "warning": RECOVERED_WARNING,
            "durationMs": _duration_ms(result) + _duration_ms(sync_result),
        }
    recovered: dict[str, object] = {
        **result,
        "sessionId": session_id,
        "recovered": False,
        "warning": RECOVERY_FAILED_WARNING,
    }
    if created:
        recovered["sessionCreated"] = True
    return recovered
