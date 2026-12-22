"""Command allowlist registry and argv construction."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from types import MappingProxyType

from .commands_core import (
    _browsers,
    _click,
    _close,
    _close_session,
    _doctor,
    _extract_discover,
    _extract_table,
    _fill,
    _logs,
    _navigate,
    _observe,
    _open,
    _press,
    _read,
    _screenshot,
    _session_list,
    _session_start,
    _session_stop,
    _status,
    _sync,
    _version,
)
from .commands_debug import (
    _debug_request,
    _debug_requests,
    _debug_start,
    _debug_stop,
)
from .commands_dialogs import (
    _dialog_accept,
    _dialog_dismiss,
    _dialog_status,
    _operation_await,
    _operation_cancel,
)
from .commands_scroll import _wheel
from .commands_tabs import _tab_borrow, _tab_return, tabs
from .validation import BadRequestError

CommandBuilder = Callable[[Mapping[str, object]], list[str]]

_COMMANDS: dict[str, CommandBuilder] = {
    "doctor": _doctor,
    "status": _status,
    "version": _version,
    "browsers": _browsers,
    "logs": _logs,
    "tabs": tabs,
    "tab borrow": _tab_borrow,
    "tab return": _tab_return,
    "session start": _session_start,
    "session list": _session_list,
    "session stop": _session_stop,
    "open": _open,
    "navigate": _navigate,
    "sync": _sync,
    "observe": _observe,
    "screenshot": _screenshot,
    "close": _close,
    "close session": _close_session,
    "click": _click,
    "fill": _fill,
    "press": _press,
    "wheel": _wheel,
    "read": _read,
    "extract discover": _extract_discover,
    "extract table": _extract_table,
    "dialog status": _dialog_status,
    "dialog accept": _dialog_accept,
    "dialog dismiss": _dialog_dismiss,
    "operation await": _operation_await,
    "operation cancel": _operation_cancel,
    "debug start": _debug_start,
    "debug requests": _debug_requests,
    "debug request": _debug_request,
    "debug stop": _debug_stop,
}
ALLOWED_COMMANDS: Mapping[str, CommandBuilder] = MappingProxyType(_COMMANDS)

# Commands whose argv accepts --tab-id to target one task tab. A
# command in this set must pass the ownership preflight when the
# request body carries tabId.
TAB_TARGETED_COMMANDS: frozenset[str] = frozenset(
    {
        "sync",
        "observe",
        "navigate",
        "screenshot",
        "click",
        "fill",
        "press",
        "wheel",
        "read",
        "extract discover",
        "extract table",
        "debug start",
        "debug requests",
        "debug request",
        "debug stop",
    }
)


def build_argv(
    command: str,
    body: Mapping[str, object],
) -> list[str]:
    """Turn a request body into an argv for bsk.

    Raise BadRequestError when the command is not allowed.
    """
    builder = ALLOWED_COMMANDS.get(command)
    if builder is None:
        raise BadRequestError(f"unknown command: {command}")
    return builder(body)
