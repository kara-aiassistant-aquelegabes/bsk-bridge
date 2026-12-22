"""Argv builder for the mouse wheel scroll command."""

from __future__ import annotations

from collections.abc import Mapping

from .commands_core import _optional_target_args
from .validation import (
    BadRequestError,
    bounded_int,
    bounded_number,
    csv_arg,
    json_arg,
    optional_flagless,
    sid,
    tab_args,
)

MAX_WHEEL_DELTA: float = 1_000_000.0
MAX_WHEEL_TIMEOUT_MS: int = 60000
WHEEL_MODIFIERS: frozenset[str] = frozenset({"alt", "ctrl", "meta", "shift"})


def _delta_arg(body: Mapping[str, object], field: str) -> str:
    """Return a validated delta as stripped text, or '' when zero."""
    raw = body.get(field)
    if raw is None:
        return ""
    value = bounded_number(body, field, -MAX_WHEEL_DELTA, MAX_WHEEL_DELTA)
    if value == 0:
        return ""
    return raw.strip() if isinstance(raw, str) else str(raw)


def _modifiers_arg(body: Mapping[str, object]) -> str | None:
    """Return the normalised modifier list, refusing unknown tokens."""
    raw = csv_arg(body, "modifiers")
    if raw is None:
        return None
    tokens = [token.strip().lower() for token in raw.split(",")]
    if any(not token for token in tokens):
        raise BadRequestError("'modifiers' must not contain an empty token")
    if any(token not in WHEEL_MODIFIERS for token in tokens):
        raise BadRequestError(
            "'modifiers' must be a subset of alt, ctrl, meta, shift"
        )
    return ",".join(tokens)


def _wheel(body: Mapping[str, object]) -> list[str]:
    """Build a mouse wheel scroll command for a session."""
    args = ["wheel", "--session", sid(body)]
    args += tab_args(body)
    target = _optional_target_args(body)
    if target is not None:
        args += [target[0], target[1]]
    delta_x = _delta_arg(body, "deltaX")
    if delta_x:
        args += ["--delta-x", delta_x]
    delta_y = _delta_arg(body, "deltaY")
    if delta_y:
        args += ["--delta-y", delta_y]
    if not delta_x and not delta_y:
        raise BadRequestError("pass a nonzero 'deltaX' or 'deltaY'")
    modifiers = _modifiers_arg(body)
    if modifiers:
        args += ["--modifiers", modifiers]
    if body.get("timeoutMs") is not None:
        timeout = bounded_int(body, "timeoutMs", 1, MAX_WHEEL_TIMEOUT_MS)
        args += ["--timeout", f"{timeout}ms"]
    observation = optional_flagless(body, "observation", limit=256)
    if observation:
        args += ["--observation", observation]
    context = optional_flagless(body, "contextId", limit=256)
    if context:
        args += ["--context", context]
    expect = json_arg(body, "expect")
    if expect is not None:
        args += ["--expect", expect]
    if body.get("json"):
        args.append("--json")
    return args
