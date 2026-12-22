"""Argv builders for the core browser and session commands."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import cast

from .validation import (
    BadRequestError,
    bounded_int,
    flagless,
    json_arg,
    optional_flagless,
    optional_sid,
    sess,
    sid,
    tab_args,
    with_json,
)


def _open(body: Mapping[str, object]) -> list[str]:
    """Open a URL in the session's browser."""
    url = flagless(body, "url", limit=8192)
    if url.lower().startswith("about:blank"):
        raise BadRequestError(
            "'about:blank' is not allowed: use 'session start' to create a "
            "session, or 'tab borrow' for an existing user tab"
        )
    args = ["open", url]
    if body.get("noFocus"):
        args.append("--no-focus")
    if body.get("incognito"):
        args.append("--incognito")
    scope = optional_flagless(body, "scope", limit=128)
    if scope:
        args = ["--scope", scope] + args
    browser = optional_flagless(body, "browser", limit=128)
    if browser:
        args += ["--browser", browser]
    session_id = optional_sid(body)
    if session_id:
        args += ["--session", session_id]
    if body.get("json"):
        args.append("--json")
    if body.get("compact"):
        args.append("--compact")
    return args


def _navigate(body: Mapping[str, object]) -> list[str]:
    """Navigate the current session to a URL."""
    url = flagless(body, "url", limit=8192)
    args = ["navigate", url]
    session_id = optional_sid(body)
    if session_id:
        args += ["--session", session_id]
    args += tab_args(body)
    context = optional_flagless(body, "context", limit=256)
    if context:
        args += ["--context", context]
    observation = optional_flagless(body, "observation", limit=256)
    if observation:
        args += ["--observation", observation]
    return args


def _sync(body: Mapping[str, object]) -> list[str]:
    """Build the target-policy cooperation sync command."""
    args = ["cooperate", "sync", "--json"]
    session_id = optional_sid(body)
    if session_id:
        args += ["--session", session_id]
    args += tab_args(body)
    if body.get("strict"):
        args += ["--policy", "strict"]
    if body.get("compact"):
        args.append("--compact")
    return args


def _screenshot(body: Mapping[str, object]) -> list[str]:
    """Build a screenshot request for the session."""
    args = sess(body, ["screenshot"])
    args += tab_args(body)
    if body.get("fullPage"):
        args.append("--full-page")
    output_path = optional_flagless(body, "outputPath", limit=4096)
    if output_path:
        args += ["--out", output_path]
    return args


def _optional_target_args(
    body: Mapping[str, object],
) -> tuple[str, str] | None:
    """Return the selector or ref flag and its value, or None."""
    selector = optional_flagless(body, "selector", limit=2048)
    ref = optional_flagless(body, "ref", limit=64)
    if selector is not None and ref is not None:
        raise BadRequestError("pass exactly one of 'selector' or 'ref'")
    if selector is not None:
        return "--selector", selector
    if ref is None:
        return None
    if not re.fullmatch(r"@?e[0-9]+", ref):
        raise BadRequestError(f"invalid ref: {ref!r}")
    return "--ref", ref


def _target_args(body: Mapping[str, object]) -> tuple[str, str]:
    """Return the selector or ref flag and require one target."""
    target = _optional_target_args(body)
    if target is None:
        raise BadRequestError("pass exactly one of 'selector' or 'ref'")
    return target


def _append_action_options(
    args: list[str],
    body: Mapping[str, object],
) -> list[str]:
    """Append the optional context, expectation and JSON options."""
    context = optional_flagless(body, "contextId", limit=256)
    if context:
        args += ["--context", context]
    expect = json_arg(body, "expect")
    if expect is not None:
        args += ["--expect", expect]
    if body.get("json"):
        args.append("--json")
    return args


def _click(body: Mapping[str, object]) -> list[str]:
    """Build a click command from a selector or a VOM reference."""
    flag, value = _target_args(body)
    args = ["click", "--session", sid(body)]
    args += tab_args(body)
    args += [flag, value]
    return _append_action_options(args, body)


def _fill(body: Mapping[str, object]) -> list[str]:
    """Build a fill command from a selector or a VOM reference."""
    if "value" not in body:
        raise BadRequestError("'value' is required")
    flag, value = _target_args(body)
    args = ["fill", "--session", sid(body)]
    args += tab_args(body)
    args += [flag, value]
    args += ["--value", str(body["value"])]
    if body.get("noClear"):
        args.append("--no-clear")
    return _append_action_options(args, body)


def _press(body: Mapping[str, object]) -> list[str]:
    """Build a key press command with an optional target."""
    key = flagless(body, "key", limit=64)
    args = ["press", key]
    target = _optional_target_args(body)
    if target is not None:
        args.extend(target)
    args += ["--session", sid(body)]
    args += tab_args(body)
    if body.get("noPopupTracking"):
        args.append("--no-popup-tracking")
    observation = optional_flagless(body, "observation", limit=256)
    if observation:
        args += ["--observation", observation]
    return _append_action_options(args, body)


def _read(body: Mapping[str, object]) -> list[str]:
    """Build a structured read command."""
    args = ["read", "--session", sid(body)]
    args += tab_args(body)
    selector = optional_flagless(body, "selector", limit=2048)
    ref = optional_flagless(body, "ref", limit=2048)
    if selector and ref:
        raise BadRequestError("pass 'selector' or 'ref', not both")
    if selector:
        args += ["--selector", selector]
    if ref:
        args += ["--ref", ref]
    fields = json_arg(body, "fields")
    if fields is not None:
        args += ["--fields-json", fields]
    if body.get("maxBytes") is not None:
        args += ["--max-bytes", str(bounded_int(body, "maxBytes", 1, 1048576))]
    if body.get("maxNodes") is not None:
        args += ["--max-nodes", str(bounded_int(body, "maxNodes", 1, 1000))]
    if body.get("timeoutMs") is not None:
        args += [
            "--timeout-ms",
            str(bounded_int(body, "timeoutMs", 100, 10000)),
        ]
    context = optional_flagless(body, "contextId", limit=256)
    if context:
        args += ["--context", context]
    return args


def _extract_discover(body: Mapping[str, object]) -> list[str]:
    """Build the extraction discovery command."""
    args = ["extract", "discover", "--session", sid(body)]
    return args + tab_args(body)


def _extract_table(body: Mapping[str, object]) -> list[str]:
    """Build a JSON table extraction command."""
    args = ["extract", "table", "--session", sid(body)]
    args += tab_args(body)
    selector = optional_flagless(body, "selector", limit=2048)
    target = optional_flagless(body, "target", limit=2048)
    if bool(selector) == bool(target):
        raise BadRequestError("pass exactly one of 'selector' or 'target'")
    if selector:
        args += ["--selector", selector]
    elif target is not None:
        args += ["--target", target]
    # CSV output writes a file beside the browser daemon, on the host's
    # disk, which the caller cannot read. Only stdout is exposed.
    if str(body.get("format") or "json").lower() != "json":
        raise BadRequestError(
            "'format' must be 'json': csv writes on the browser host"
        )
    args += ["--format", "json"]
    if body.get("maxRows") is not None:
        args += ["--max-rows", str(bounded_int(body, "maxRows", 1, 5000))]
    return args


def _session_start(body: Mapping[str, object]) -> list[str]:
    """Start a new browser session with a JSON reply."""
    args = ["session", "start"]
    browser = optional_flagless(body, "browser", limit=128)
    if browser:
        args += ["--browser", browser]
    scope = optional_flagless(body, "scope", limit=128)
    if scope:
        args += ["--scope", scope]
    if body.get("incognito"):
        args.append("--incognito")
    if body.get("noFocus"):
        args.append("--no-focus")
    args.append("--json")
    return args


def _session_list(body: Mapping[str, object]) -> list[str]:
    """List sessions, optionally with the JSON envelope."""
    return with_json(["session", "list"], body)


def _session_stop(body: Mapping[str, object]) -> list[str]:
    """Stop one session by id."""
    return ["session", "stop", sid(body)]


def _close(body: Mapping[str, object]) -> list[str]:
    """Close the current session, a session or a scope."""
    session_id = optional_sid(body)
    scope = optional_flagless(body, "scope", limit=128)
    if session_id and scope:
        raise BadRequestError("pass 'sessionId' or 'scope', not both")
    if session_id:
        return ["close", "--session", session_id]
    if scope:
        return ["close", "--scope", scope]
    return ["close"]


def _close_session(body: Mapping[str, object]) -> list[str]:
    """Close one session by id."""
    return ["close", "--session", sid(body)]


def _observe(body: Mapping[str, object]) -> list[str]:
    """Observe the current page of a session."""
    args = sess(body, ["observe"])
    return args + tab_args(body)


def _doctor(body: Mapping[str, object]) -> list[str]:
    """Run the bsk compatibility checks."""
    return with_json(["doctor"], body)


def _status(body: Mapping[str, object]) -> list[str]:
    """Read the daemon status."""
    return with_json(["status"], body)


def _version(body: Mapping[str, object]) -> list[str]:
    """Read the bsk CLI version."""
    return ["--version"]


def _browsers(body: Mapping[str, object]) -> list[str]:
    """List connected browsers."""
    return with_json(["browsers"], body)


def _logs(body: Mapping[str, object]) -> list[str]:
    """Read the daemon log tail with the line cap applied."""
    raw = body.get("lines", 40)
    lines = min(int(cast(int | str, raw)), 200)
    return ["logs", "--lines", str(lines)]
