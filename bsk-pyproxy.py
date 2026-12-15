#!/usr/bin/env python3
"""
HTTP bridge for the BrowserSkill CLI (`bsk`).

Runs on the host that owns the browser daemon, so a caller that cannot reach a
Windows named pipe (a container, another machine on the tailnet) can still drive
the browser through a small, authenticated, allowlisted HTTP endpoint.

Usage:
    python3 bsk-pyproxy.py

Configuration, in precedence order: the process environment, then a `.env` file
beside this script, then the default.

    BSK_PROXY_TOKEN   bearer token, required, at least 16 chars of [A-Za-z0-9_-]
    BSK_PROXY_PORT    listen port; 0 asks the OS for a free one
    BSK_PROXY_BIND    listen address, default 127.0.0.1
    BSK_PROXY_BSK     path to the bsk binary, required
    BSK_PROXY_HOME    optional BSK_HOME passed to every child
    BSK_LOG_FILE      audit log path; empty disables the log

Nothing in this file knows where the bridge is deployed: every address, path and
token comes from configuration. That is what lets it be published as-is.
"""

import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV_FILE = Path(os.environ.get("BSK_ENV_FILE") or (HERE / ".env"))


def load_env_file(path):
    """Parse a KEY=VALUE file. Returns {} when the file is absent."""
    values = {}
    if not path.is_file():
        return values
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        sys.stderr.write(f"WARNING: cannot read {path}: {exc}\n")
        return values
    for lineno, line in enumerate(raw.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            sys.stderr.write(f"WARNING: {path}:{lineno}: ignoring line without '='\n")
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            sys.stderr.write(f"WARNING: {path}:{lineno}: invalid key {key!r}\n")
            continue
        values[key] = value
    return values


_FILE_ENV = load_env_file(ENV_FILE)


def cfg(name, default=None):
    """Environment variable wins over .env, which wins over the default."""
    if name in os.environ and os.environ[name] != "":
        return os.environ[name]
    return _FILE_ENV.get(name, default)


PORT = int(cfg("BSK_PROXY_PORT", "5280"))
BIND = cfg("BSK_PROXY_BIND", "127.0.0.1")
TOKEN = (cfg("BSK_PROXY_TOKEN") or "").strip()
BSK_CMD = (cfg("BSK_PROXY_BSK") or "").strip()
BSK_HOME = (cfg("BSK_PROXY_HOME") or "").strip()
LOG_FILE = Path(cfg("BSK_LOG_FILE") or "").expanduser() if cfg("BSK_LOG_FILE") else None

MAX_BODY = 16384
EXEC_TIMEOUT = 120
MAX_CONCURRENT = 3
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{16,}$")


class BadRequest(Exception):
    pass


def _need(body, field, args):
    if not body.get(field):
        raise BadRequest(f"'{field}' is required")
    return args


def _sess(body, base):
    args = list(base)
    if body.get("sessionId"):
        args += ["--session", str(body["sessionId"])]
    return args


SESSION_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_-]{0,63}$")

# Parts `bsk debug request` accepts, as its own documentation lists them.
DEBUG_PARTS = ("request", "response", "headers", "timing")


def _sid(body):
    """A validated session id: it must never be readable as a flag."""
    value = body.get("sessionId")
    if not value:
        raise BadRequest("'sessionId' is required")
    text = str(value)
    if not SESSION_RE.match(text):
        raise BadRequest(f"invalid sessionId: {value!r}")
    return text


def _flagless(body, field, required=True, limit=2048):
    """A value passed as its own argv element, so a leading dash is refused.

    There is no shell in the child call, so the only way a value can change the
    meaning of the command is by being parsed as an option. Rejecting a leading
    '-' closes that, and the length cap keeps one request from building an
    argument the child cannot read.
    """
    value = body.get(field)
    if value is None or value == "":
        if required:
            raise BadRequest(f"'{field}' is required")
        return None
    text = str(value)
    if text.startswith("-"):
        raise BadRequest(f"'{field}' must not start with '-'")
    if len(text) > limit:
        raise BadRequest(f"'{field}' is longer than {limit} characters")
    return text


def _json_arg(body, field):
    """A JSON payload re-serialised as one compact argument.

    Accepts a decoded value or its JSON text. Either way the child receives
    valid JSON and nothing that parses as a flag.
    """
    if field not in body or body[field] is None:
        return None
    value = body[field]
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError as exc:
            raise BadRequest(f"'{field}' is not valid JSON: {exc}")
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def _bounded_int(body, field, low, high):
    try:
        value = int(body[field])
    except (TypeError, ValueError):
        raise BadRequest(f"'{field}' must be an integer")
    if value < low or value > high:
        raise BadRequest(f"'{field}' must be between {low} and {high}")
    return value


def _open(body):
    if not body.get("url"):
        raise BadRequest("'url' is required")
    args = ["open", str(body["url"])]
    if body.get("noFocus"):
        args.append("--no-focus")
    if body.get("incognito"):
        args.append("--incognito")
    if body.get("scope"):
        args = ["--scope", str(body["scope"])] + args
    if body.get("browser"):
        args += ["--browser", str(body["browser"])]
    if body.get("json"):
        args.append("--json")
    if body.get("compact"):
        args.append("--compact")
    return args


def _nav(body):
    if not body.get("url"):
        raise BadRequest("'url' is required")
    args = ["navigate", str(body["url"])]
    if body.get("sessionId"):
        args += ["--session", str(body["sessionId"])]
    if body.get("context"):
        args += ["--context", str(body["context"])]
    if body.get("observation"):
        args += ["--observation", str(body["observation"])]
    return args


def _sync(body):
    args = ["cooperate", "sync", "--json"]
    if body.get("sessionId"):
        args += ["--session", str(body["sessionId"])]
    if body.get("strict"):
        args += ["--policy", "strict"]
    if body.get("compact"):
        args.append("--compact")
    return args


def _shot(body):
    args = _sess(body, ["screenshot"])
    if body.get("fullPage"):
        args.append("--full-page")
    if body.get("outputPath"):
        args += ["--out", str(body["outputPath"])]
    return args


def _click(body):
    if not body.get("sessionId") or not body.get("selector"):
        raise BadRequest("'sessionId' and 'selector' are required")
    return ["click", "--session", str(body["sessionId"]), "--selector", str(body["selector"])]


def _fill(body):
    if not body.get("sessionId") or not body.get("selector") or "value" not in body:
        raise BadRequest("'sessionId', 'selector' and 'value' are required")
    return [
        "fill", "--session", str(body["sessionId"]),
        "--selector", str(body["selector"]),
        "--value", str(body["value"]),
    ]


def _read(body):
    args = ["read", "--session", _sid(body)]
    selector = _flagless(body, "selector", required=False)
    ref = _flagless(body, "ref", required=False)
    if selector and ref:
        raise BadRequest("pass 'selector' or 'ref', not both")
    if selector:
        args += ["--selector", selector]
    if ref:
        args += ["--ref", ref]
    fields = _json_arg(body, "fields")
    if fields is not None:
        args += ["--fields-json", fields]
    if body.get("maxBytes") is not None:
        args += ["--max-bytes", str(_bounded_int(body, "maxBytes", 1, 1048576))]
    return args


def _extract_discover(body):
    return ["extract", "discover", "--session", _sid(body)]


def _extract_table(body):
    args = ["extract", "table", "--session", _sid(body)]
    selector = _flagless(body, "selector", required=False)
    target = _flagless(body, "target", required=False)
    if bool(selector) == bool(target):
        raise BadRequest("pass exactly one of 'selector' or 'target'")
    args += ["--selector", selector] if selector else ["--target", target]
    # CSV output writes a file beside the browser daemon, on the host's disk,
    # which the caller cannot read. Only the stdout form is exposed.
    if str(body.get("format") or "json").lower() != "json":
        raise BadRequest("'format' must be 'json': csv writes on the browser host")
    args += ["--format", "json"]
    if body.get("maxRows") is not None:
        args += ["--max-rows", str(_bounded_int(body, "maxRows", 1, 5000))]
    return args


def _debug_start(body):
    return ["debug", "start", "--session", _sid(body), "--name", _flagless(body, "name")]


def _debug_requests(body):
    args = ["debug", "requests", "--session", _sid(body)]
    kind = _flagless(body, "kind", required=False)
    url = _flagless(body, "url", required=False)
    if kind:
        args += ["--kind", kind]
    if url:
        args += ["--url", url]
    return args


def _debug_request(body):
    request_id = _flagless(body, "requestId")
    part = str(body.get("part") or "response").lower()
    if part not in DEBUG_PARTS:
        raise BadRequest(f"'part' must be one of {', '.join(DEBUG_PARTS)}")
    args = ["debug", "request", request_id, "--session", _sid(body), "--part", part]
    pointer = _flagless(body, "pointer", required=False)
    if pointer:
        args += ["--pointer", pointer]
    return args


def _debug_stop(body):
    return ["debug", "stop", "--session", _sid(body)]


# The security boundary of this program. A command missing here is refused
# before any process is created, whatever the caller asks for.
ALLOWED_COMMANDS = {
    "doctor": lambda b: ["doctor"],
    "status": lambda b: ["status"],
    "version": lambda b: ["--version"],
    "browsers": lambda b: ["browsers"],
    "logs": lambda b: ["logs", "--lines", str(min(int(b.get("lines", 40)), 200))],
    "tabs": lambda b: _sess(b, ["tab", "list"]),
    "session start": lambda b: ["session", "start", "--json"],
    "session list": lambda b: ["session", "list"],
    "session stop": lambda b: _need(b, "sessionId", ["session", "stop", str(b.get("sessionId", ""))]),
    "open": _open,
    "navigate": _nav,
    "sync": _sync,
    "observe": lambda b: _sess(b, ["observe"]),
    "screenshot": _shot,
    "close": lambda b: ["close"],
    "close session": lambda b: _need(b, "sessionId", ["close", "--session", str(b.get("sessionId", ""))]),
    "click": _click,
    "fill": _fill,
    "read": _read,
    "extract discover": _extract_discover,
    "extract table": _extract_table,
    "debug start": _debug_start,
    "debug requests": _debug_requests,
    "debug request": _debug_request,
    "debug stop": _debug_stop,
}

_active = 0
_lock = threading.Lock()


def build_argv(command, body):
    """Turn a request body into an argv for bsk. Raises BadRequest."""
    builder = ALLOWED_COMMANDS.get(command)
    if builder is None:
        raise BadRequest(f"unknown command: {command}")
    return builder(body)


def audit(entry):
    if not LOG_FILE:
        return
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} {json.dumps(entry)}\n")
    except OSError as exc:
        sys.stderr.write(f"audit log write failed: {exc}\n")


DAEMON_HINT = (
    "The bsk daemon is not reachable. Start it on the host in a context that "
    "outlives client calls: a normal terminal on the desktop, not a process "
    "inside a job object or service sandbox. Then confirm with `bsk status`. "
    "This proxy runs with BSK_AUTO_START=0 and never spawns a daemon."
)


def run_bsk(args):
    """Run bsk once. Returns the reply payload; never raises for a bsk failure."""
    global _active
    started = time.time()
    with _lock:
        if _active >= MAX_CONCURRENT:
            return {"ok": False, "error": "too many concurrent calls", "durationMs": 0}
        _active += 1
    try:
        env = dict(os.environ)
        # A client must never try to detach a daemon it is not allowed to
        # create: on Windows the WSL interop job object refuses, with os error 5.
        env["BSK_AUTO_START"] = "0"
        if BSK_HOME:
            env["BSK_HOME"] = BSK_HOME
        if not BSK_CMD:
            return {"ok": False, "error": "BSK_PROXY_BSK is not configured", "durationMs": 0}
        try:
            proc = subprocess.run(
                [BSK_CMD, *args], capture_output=True, timeout=EXEC_TIMEOUT, env=env
            )
        except FileNotFoundError:
            return {"ok": False, "error": f"bsk executable not found: {BSK_CMD}", "durationMs": 0}
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "error": f"bsk command timed out after {EXEC_TIMEOUT}s",
                "durationMs": int((time.time() - started) * 1000),
            }
        except OSError as exc:
            return {"ok": False, "error": str(exc), "durationMs": 0}

        elapsed = int((time.time() - started) * 1000)
        out = proc.stdout.decode("utf-8", "replace").strip()
        err = proc.stderr.decode("utf-8", "replace").strip()
        if proc.returncode == 0:
            return {"ok": True, "stdout": out, "stderr": err, "durationMs": elapsed}
        hint = None
        if "does not allow breakaway" in err or "os error 5" in err or "Acesso negado" in err:
            hint = DAEMON_HINT
        return {
            "ok": False,
            "stdout": out,
            "error": err or f"exit code {proc.returncode}",
            "code": proc.returncode,
            "durationMs": elapsed,
            **({"hint": hint} if hint else {}),
        }
    finally:
        with _lock:
            _active -= 1


class Handler(BaseHTTPRequestHandler):
    server_version = "bsk-pyproxy"
    protocol_version = "HTTP/1.1"
    # One request per connection. With keep-alive, a body larger than the
    # handler's read window desynchronises the parser: the body is parsed as a
    # request line and answered 501. Closing keeps the framing unambiguous.
    close_connection = True

    def log_message(self, fmt, *args):
        pass

    def _json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def _authorized(self):
        header = self.headers.get("Authorization") or ""
        if not header.startswith("Bearer "):
            return False
        # Constant-time on purpose: a plain `==` leaks the shared prefix length
        # through response timing. tests/test_auth_timing.py pins this.
        return secrets.compare_digest(header[7:], TOKEN)

    def do_GET(self):
        if self.path == "/health":
            self._json(200, {"status": "ok", "bsk": BSK_CMD, "port": self.server.server_address[1]})
            return
        self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/":
            self._json(404, {"error": "not found"})
            return
        if not self._authorized():
            self._json(401, {"error": "missing or invalid bearer token"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            self._json(413, {"error": "body too large"})
            return
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError as exc:
            self._json(400, {"error": f"invalid JSON: {exc}"})
            return
        command = body.get("command")
        if not isinstance(command, str):
            self._json(400, {"error": "'command' is required"})
            return
        try:
            argv = build_argv(command, body)
        except BadRequest as exc:
            self._json(400, {"error": str(exc)})
            return
        except (TypeError, ValueError) as exc:
            self._json(400, {"error": f"invalid argument: {exc}"})
            return
        result = run_bsk(argv)
        audit({"command": command, "ok": result.get("ok"), "ms": result.get("durationMs")})
        self._json(200, result)


def main():
    if not TOKEN_RE.match(TOKEN or ""):
        sys.stderr.write(
            "ERROR: BSK_PROXY_TOKEN is required: at least 16 characters of [A-Za-z0-9_-].\n"
            f"       Set it in {ENV_FILE} or in the environment.\n"
        )
        return 1
    server = ThreadingHTTPServer((BIND, PORT), Handler)
    host, port = server.server_address[0], server.server_address[1]
    print(f"listening on {host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
