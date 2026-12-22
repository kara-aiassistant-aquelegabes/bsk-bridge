"""Argument validation shared by the command builders.

Values become argv elements without a shell, so the only way a value can
change the command is by reading as an option. Every validator refuses a
leading dash and a length over its limit.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping, Sequence
from typing import cast

SESSION_RE: re.Pattern[str] = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_-]{0,63}$")
TAB_ID_RE: re.Pattern[str] = re.compile(r"^[1-9][0-9]{0,18}$")
_NUMBER_RE: re.Pattern[str] = re.compile(
    r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$"
)
_MAX_TAB_ID: int = 2**63 - 1


class BadRequestError(Exception):
    """A request the bridge refuses before starting a child process."""


def _clean_flagless(value: object, field: str, limit: int) -> str:
    """Validate one value passed as its own argv element."""
    text = str(value)
    if text.startswith("-"):
        raise BadRequestError(f"'{field}' must not start with '-'")
    if len(text) > limit:
        raise BadRequestError(f"'{field}' is longer than {limit} characters")
    if "\x00" in text:
        raise BadRequestError(f"'{field}' must not contain NUL")
    return text


def flagless(
    body: Mapping[str, object],
    field: str,
    limit: int = 2048,
) -> str:
    """Return a required value that must not read as a flag."""
    value = body.get(field)
    if value is None or value == "":
        raise BadRequestError(f"'{field}' is required")
    return _clean_flagless(value, field, limit)


def optional_flagless(
    body: Mapping[str, object],
    field: str,
    limit: int = 2048,
) -> str | None:
    """Return an optional value, refusing one that reads as a flag."""
    value = body.get(field)
    if value is None or value == "":
        return None
    return _clean_flagless(value, field, limit)


def sid(body: Mapping[str, object]) -> str:
    """Return a validated session id."""
    value = body.get("sessionId")
    if not value:
        raise BadRequestError("'sessionId' is required")
    text = str(value)
    if not SESSION_RE.match(text):
        raise BadRequestError(f"invalid sessionId: {value!r}")
    return text


def optional_sid(body: Mapping[str, object]) -> str | None:
    """Return a validated session id when the body carries one."""
    value = body.get("sessionId")
    if value is None or value == "":
        return None
    return sid(body)


def tab_id(body: Mapping[str, object]) -> int:
    """Return a positive 64-bit browser tab id."""
    value = body.get("tabId")
    if value is None or value == "":
        raise BadRequestError("'tabId' is required")
    if isinstance(value, bool):
        raise BadRequestError("'tabId' must be a positive integer")
    if isinstance(value, int):
        if value <= 0 or value > _MAX_TAB_ID:
            raise BadRequestError("'tabId' must be a positive 64-bit integer")
        return value
    text = str(value)
    if not TAB_ID_RE.fullmatch(text):
        raise BadRequestError("'tabId' must be a positive integer")
    number = int(text)
    if number > _MAX_TAB_ID:
        raise BadRequestError("'tabId' must be a positive 64-bit integer")
    return number


def optional_tab_id(body: Mapping[str, object]) -> int | None:
    """Return a validated tab id when the body carries one."""
    value = body.get("tabId")
    if value is None or value == "":
        return None
    return tab_id(body)


def tab_args(body: Mapping[str, object]) -> list[str]:
    """Return the --tab-id flag when the body targets one task tab.

    A task tab lives inside a session, so a body that sets tabId
    without a sessionId is refused before any child starts.
    """
    tab = optional_tab_id(body)
    if tab is None:
        return []
    if optional_sid(body) is None:
        raise BadRequestError("'sessionId' is required when 'tabId' is set")
    return ["--tab-id", str(tab)]


def sess(body: Mapping[str, object], base: Sequence[str]) -> list[str]:
    """Append the optional session argument to one command argv."""
    args = list(base)
    session_id = optional_sid(body)
    if session_id:
        args += ["--session", session_id]
    return args


def text_arg(
    body: Mapping[str, object],
    field: str,
    limit: int = 2048,
) -> str | None:
    """Return free text that may be empty but not read as a flag."""
    if field not in body or body[field] is None:
        return None
    text = str(body[field])
    if text.startswith("-"):
        raise BadRequestError(f"'{field}' must not start with '-'")
    if len(text) > limit:
        raise BadRequestError(f"'{field}' is longer than {limit} characters")
    if "\x00" in text:
        raise BadRequestError(f"'{field}' must not contain NUL")
    return text


def csv_arg(
    body: Mapping[str, object],
    field: str,
    limit: int = 512,
) -> str | None:
    """Return an optional comma-separated filter."""
    value = body.get(field)
    if value is None or value == "":
        return None
    if isinstance(value, (list, tuple)):
        text = ",".join(str(item) for item in value)
    else:
        text = str(value)
    if text.startswith("-"):
        raise BadRequestError(f"'{field}' must not start with '-'")
    if len(text) > limit:
        raise BadRequestError(f"'{field}' is longer than {limit} characters")
    return text


def with_json(
    args: Sequence[str],
    body: Mapping[str, object],
) -> list[str]:
    """Append --json when the caller asks for the JSON envelope."""
    return list(args) + (["--json"] if body.get("json") else [])


def json_arg(body: Mapping[str, object], field: str) -> str | None:
    """Return one JSON payload re-serialised as a compact argument."""
    if field not in body or body[field] is None:
        return None
    value = body[field]
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError as exc:
            raise BadRequestError(
                f"'{field}' is not valid JSON: {exc}"
            ) from exc
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def bounded_int(
    body: Mapping[str, object],
    field: str,
    low: int,
    high: int,
) -> int:
    """Read an integer from the body and check its bounds."""
    try:
        value = int(cast(int | str, body[field]))
    except (TypeError, ValueError) as exc:
        raise BadRequestError(f"'{field}' must be an integer") from exc
    if value < low or value > high:
        raise BadRequestError(f"'{field}' must be between {low} and {high}")
    return value


def bounded_number(
    body: Mapping[str, object],
    field: str,
    low: float,
    high: float,
) -> float:
    """Read a finite number from the body and check its bounds.

    Accept an int, a float or a numeric string. Booleans, empty
    strings, non-finite values and values outside the bounds are
    refused.
    """
    raw = body.get(field)
    if isinstance(raw, bool):
        raise BadRequestError(f"'{field}' must be a finite number")
    if isinstance(raw, (int, float)):
        text = str(raw)
    elif isinstance(raw, str):
        text = raw.strip()
    else:
        raise BadRequestError(f"'{field}' must be a finite number")
    if not text or not _NUMBER_RE.fullmatch(text):
        raise BadRequestError(f"'{field}' must be a finite number")
    number = float(text)
    if not math.isfinite(number):
        raise BadRequestError(f"'{field}' must be a finite number")
    if number < low or number > high:
        raise BadRequestError(f"'{field}' must be between {low} and {high}")
    return number
