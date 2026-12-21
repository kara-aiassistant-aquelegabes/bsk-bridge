"""Argv builders for native dialog and suspended-operation commands."""

from __future__ import annotations

from collections.abc import Mapping

from .validation import bounded_int, flagless, sid, text_arg


def _dialog_status(body: Mapping[str, object]) -> list[str]:
    """Read pending native dialogs for a session."""
    return ["dialog", "status", "--session", sid(body), "--json"]


def _dialog_accept(body: Mapping[str, object]) -> list[str]:
    """Decide a pending dialog with an optional prompt text."""
    args = [
        "dialog",
        "accept",
        flagless(body, "dialogId", limit=256),
        "--session",
        sid(body),
    ]
    if "text" in body and body["text"] is not None:
        args += ["--text", text_arg(body, "text") or ""]
    args.append("--json")
    return args


def _dialog_dismiss(body: Mapping[str, object]) -> list[str]:
    """Dismiss a pending dialog."""
    return [
        "dialog",
        "dismiss",
        flagless(body, "dialogId", limit=256),
        "--session",
        sid(body),
        "--json",
    ]


def _operation_await(body: Mapping[str, object]) -> list[str]:
    """Retrieve the original result of a suspended operation."""
    args = [
        "operation",
        "await",
        flagless(body, "operationId", limit=256),
        "--session",
        sid(body),
    ]
    if body.get("waitMs") is not None:
        args += ["--wait-ms", str(bounded_int(body, "waitMs", 0, 60000))]
    args.append("--json")
    return args


def _operation_cancel(body: Mapping[str, object]) -> list[str]:
    """Cancel an outstanding operation."""
    return [
        "operation",
        "cancel",
        flagless(body, "operationId", limit=256),
        "--session",
        sid(body),
        "--json",
    ]
