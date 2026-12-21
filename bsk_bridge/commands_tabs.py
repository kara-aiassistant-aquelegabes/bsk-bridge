"""Argv builders for the browser tab commands."""

from __future__ import annotations

from collections.abc import Mapping

from .validation import bounded_int, sess, sid, tab_id, with_json

MAX_BORROW_TIMEOUT_MS: int = 90000


def tabs(body: Mapping[str, object]) -> list[str]:
    """List the tabs visible to a session."""
    return with_json(sess(body, ["tab", "list"]), body)


def _tab_borrow(body: Mapping[str, object]) -> list[str]:
    """Borrow a user tab into the session's Agent Window."""
    args = [
        "tab",
        "borrow",
        str(tab_id(body)),
        "--session",
        sid(body),
    ]
    if body.get("timeoutMs") is not None:
        timeout = bounded_int(body, "timeoutMs", 1, MAX_BORROW_TIMEOUT_MS)
        args += ["--timeout", f"{timeout}ms"]
    args.append("--json")
    return args


def _tab_return(body: Mapping[str, object]) -> list[str]:
    """Return a borrowed user tab to its origin window."""
    return [
        "tab",
        "return",
        str(tab_id(body)),
        "--session",
        sid(body),
        "--json",
    ]
