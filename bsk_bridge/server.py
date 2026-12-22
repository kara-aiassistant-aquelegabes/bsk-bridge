"""HTTP server for the bsk bridge."""

from __future__ import annotations

import json
import secrets
import uuid
from collections.abc import Iterator, Mapping
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import cast

from .commands import TAB_TARGETED_COMMANDS, build_argv
from .runner import BskRunner, owned_tab_ids, tab_check_args
from .validation import (
    BadRequestError,
    optional_flagless,
    optional_sid,
    optional_tab_id,
    sid,
)

TARGET_FIELDS: tuple[str, ...] = ("dialogId", "operationId", "tabId")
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


class BridgeServer(ThreadingHTTPServer):
    """HTTP server carrying the runner and the shared token."""

    def __init__(
        self,
        server_address: tuple[str, int],
        runner: BskRunner,
        token: str,
    ) -> None:
        """Bind the server settings and the request handler class."""
        self.runner = runner
        self.token = token
        super().__init__(server_address, ProxyHandler)


class ProxyHandler(BaseHTTPRequestHandler):
    """Serve the health probe and the authenticated command endpoint."""

    server_version = "bsk-pyproxy"
    protocol_version = "HTTP/1.1"
    # One request per connection keeps the body framing unambiguous.
    close_connection = True

    @property
    def _bridge(self) -> BridgeServer:
        """Return the typed bridge server for this request."""
        return cast(BridgeServer, self.server)

    def log_message(self, format: str, *args: object) -> None:
        """Suppress the default per-request stderr log."""
        pass

    def _json(self, status: int, payload: Mapping[str, object]) -> None:
        """Write one JSON response and close the connection."""
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def _error(
        self,
        status: int,
        error: str,
        error_code: str,
        request_id: str,
    ) -> None:
        """Write one proxy-level error response."""
        self._json(status, self._error_payload(error, error_code, request_id))

    def _error_payload(
        self,
        error: str,
        error_code: str,
        request_id: str,
    ) -> dict[str, object]:
        """Build one proxy-level error payload."""
        return {
            "ok": False,
            "error": error,
            "errorCode": error_code,
            "requestId": request_id,
        }

    def _authorized(self) -> bool:
        """Check the bearer token in constant time."""
        header = self.headers.get("Authorization") or ""
        if not header.startswith("Bearer "):
            return False
        token = self._bridge.token
        return secrets.compare_digest(header[7:], token)

    def do_GET(self) -> None:  # noqa: N802
        """Answer the unauthenticated health probe."""
        if self.path == "/health":
            address = cast(tuple[str, int], self.server.server_address)
            self._json(
                200,
                {
                    "status": "ok",
                    "bsk": self._bridge.runner.bsk_cmd,
                    "port": address[1],
                },
            )
            return
        self._json(404, {"error": "not found"})

    def _read_body(self, request_id: str) -> dict[str, object] | None:
        """Parse the request body or write the appropriate error."""
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            self._error(
                400,
                "invalid Content-Length",
                "invalid_request",
                request_id,
            )
            return None
        max_body = self._bridge.runner.limits.max_body_bytes
        if length > max_body:
            self._error(413, "body too large", "request_too_large", request_id)
            return None
        try:
            raw = self.rfile.read(length) or b"{}"
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            self._error(
                400,
                f"invalid JSON: {exc}",
                "invalid_request",
                request_id,
            )
            return None
        if not isinstance(parsed, dict):
            self._error(
                400,
                "request body must be a JSON object",
                "invalid_request",
                request_id,
            )
            return None
        return cast(dict[str, object], parsed)

    def _audit(
        self,
        request_id: str,
        command: str,
        body: Mapping[str, object],
        result: Mapping[str, object],
    ) -> None:
        """Record one completed call without page text or payloads."""
        entry: dict[str, object] = {
            "requestId": request_id,
            "command": command,
            "ok": result.get("ok"),
            "ms": result.get("durationMs", 0),
        }
        if result.get("errorCode"):
            entry["errorCode"] = result["errorCode"]
        for target_field in TARGET_FIELDS:
            if body.get(target_field):
                entry["targetId"] = str(body[target_field])
                break
        self._bridge.runner.audit(entry)

    def _tab_preflight(
        self,
        command: str,
        body: Mapping[str, object],
        request_id: str,
    ) -> tuple[int, dict[str, object]] | None:
        """Check task-tab ownership before the requested command runs.

        Return (status, payload) when the call must not proceed, else
        None. A preflight failure propagates bsk's reply; an unreadable
        or truncated tab list fails closed as tab_check_failed.
        """
        if command not in TAB_TARGETED_COMMANDS:
            return None
        tab = optional_tab_id(body)
        if tab is None:
            return None
        session_id = sid(body)
        reply = self._bridge.runner.run(tab_check_args(session_id))
        if not reply.get("ok"):
            return 200, {**reply, "requestId": request_id}
        owned = owned_tab_ids(reply)
        if owned is None:
            return 200, self._error_payload(
                "cannot read the session's agent tabs",
                "tab_check_failed",
                request_id,
            )
        if tab not in owned:
            return 403, self._error_payload(
                f"tab {tab} is not owned by this session; "
                "use tab borrow for a user tab",
                "tab_not_owned",
                request_id,
            )
        return None

    def _open_snapshot(self) -> dict[str, str | None] | None:
        """Read the sessions before open, or None when unreadable."""
        reply = self._bridge.runner.run(["session", "list", "--json"])
        return _parse_sessions(reply)

    def _run_open(
        self,
        body: Mapping[str, object],
        argv: list[str],
    ) -> dict[str, object]:
        """Run open and recover one created session after the marker."""
        explicit_sid = optional_sid(body)
        snapshot: dict[str, str | None] | None = None
        if explicit_sid is None:
            snapshot = self._open_snapshot()
        result = self._bridge.runner.run(argv)
        if result.get("ok") or not _has_observation_marker(result):
            return result
        session_id = explicit_sid
        created = False
        if session_id is None:
            if snapshot is None:
                return result
            current = self._open_snapshot()
            if current is None:
                return result
            browser = optional_flagless(body, "browser", limit=128)
            session_id = _new_session_id(snapshot, current, browser)
            if session_id is None:
                return result
            created = True
        sync_result = self._bridge.runner.run(
            _recovery_sync_args(body, session_id)
        )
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

    def do_POST(self) -> None:  # noqa: N802
        """Run one allowlisted command for an authenticated caller."""
        request_id = uuid.uuid4().hex
        if self.path != "/":
            self._error(404, "not found", "invalid_request", request_id)
            return
        if not self._authorized():
            self._error(
                401,
                "missing or invalid bearer token",
                "auth_failed",
                request_id,
            )
            return
        body = self._read_body(request_id)
        if body is None:
            return
        command = body.get("command")
        if not isinstance(command, str):
            self._error(
                400,
                "'command' is required",
                "invalid_request",
                request_id,
            )
            return
        try:
            argv = build_argv(command, body)
        except BadRequestError as exc:
            self._error(400, str(exc), "invalid_request", request_id)
            return
        except (TypeError, ValueError) as exc:
            self._error(
                400,
                f"invalid argument: {exc}",
                "invalid_request",
                request_id,
            )
            return
        refusal = self._tab_preflight(command, body, request_id)
        if refusal is not None:
            status, payload = refusal
            self._audit(request_id, command, body, payload)
            self._json(status, payload)
            return
        if command == "open":
            result = self._run_open(body, argv)
        else:
            result = self._bridge.runner.run(argv)
        result = {**result, "requestId": request_id}
        self._audit(request_id, command, body, result)
        self._json(200, result)


def create_server(
    address: tuple[str, int],
    runner: BskRunner,
    token: str,
) -> BridgeServer:
    """Create the bridge server for one runtime configuration."""
    return BridgeServer(address, runner, token)
