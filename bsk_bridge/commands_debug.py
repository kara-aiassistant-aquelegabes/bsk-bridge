"""Argv builders for the network debug commands."""

from __future__ import annotations

from collections.abc import Mapping

from .validation import (
    BadRequestError,
    bounded_int,
    csv_arg,
    flagless,
    optional_flagless,
    sid,
    tab_args,
)

DEBUG_PARTS: tuple[str, ...] = (
    "metadata",
    "request",
    "response",
    "headers",
    "timing",
)


def _debug_start(body: Mapping[str, object]) -> list[str]:
    """Start a network debug capture for a session."""
    args = ["debug", "start", "--session", sid(body)]
    args += tab_args(body)
    args += ["--name", flagless(body, "name")]
    if body.get("json"):
        args.append("--json")
    return args


def _debug_requests(body: Mapping[str, object]) -> list[str]:
    """List captured requests with the native filters."""
    args = ["debug", "requests", "--session", sid(body)]
    args += tab_args(body)
    filters = (
        ("kind", "--kind"),
        ("url", "--url"),
        ("method", "--method"),
        ("resourceType", "--resource-type"),
        ("state", "--state"),
    )
    for field, flag in filters:
        value = optional_flagless(body, field)
        if value:
            args += [flag, value]
    fields = csv_arg(body, "fields")
    if fields:
        args += ["--fields", fields]
    if body.get("status") is not None:
        args += ["--status", str(bounded_int(body, "status", 100, 599))]
    if body.get("limit") is not None:
        args += ["--limit", str(bounded_int(body, "limit", 1, 100))]
    if body.get("budget") is not None:
        args += ["--budget", str(bounded_int(body, "budget", 4096, 262144))]
    if body.get("since") is not None:
        args += ["--since", str(bounded_int(body, "since", 0, 2**63 - 1))]
    if body.get("json"):
        args.append("--json")
    return args


def _debug_request(body: Mapping[str, object]) -> list[str]:
    """Read one captured request part with optional slicing."""
    request_id = flagless(body, "requestId")
    part = str(body.get("part") or "response").lower()
    if part not in DEBUG_PARTS:
        raise BadRequestError(
            f"'part' must be one of {', '.join(DEBUG_PARTS)}"
        )
    args = ["debug", "request", request_id, "--session", sid(body)]
    args += tab_args(body)
    args += ["--part", part]
    pointer = optional_flagless(body, "pointer")
    if pointer:
        args += ["--pointer", pointer]
    if body.get("maxChars") is not None:
        args += ["--max-chars", str(bounded_int(body, "maxChars", 1, 16384))]
    if body.get("offset") is not None:
        args += ["--offset", str(bounded_int(body, "offset", 0, 65536))]
    if body.get("json"):
        args.append("--json")
    return args


def _debug_stop(body: Mapping[str, object]) -> list[str]:
    """Stop the network debug capture for a session."""
    args = ["debug", "stop", "--session", sid(body)]
    args += tab_args(body)
    if body.get("json"):
        args.append("--json")
    return args
