"""Argv builders for the browser tab commands."""

from __future__ import annotations

from collections.abc import Mapping

from .validation import sess, with_json


def tabs(body: Mapping[str, object]) -> list[str]:
    """List the tabs visible to a session."""
    return with_json(sess(body, ["tab", "list"]), body)
