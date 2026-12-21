"""Tests for the bsk bridge proxy: auth, health and startup."""

import http.client
import json
import os
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PYPROXY = REPO / "bsk-pyproxy.py"


def make_fake(script):
    """Write an executable shell script and return its path."""
    fd, name = tempfile.mkstemp(prefix="fake-bsk-", suffix=".sh")
    os.write(fd, script.encode())
    os.close(fd)
    path = Path(name)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


def make_tab_fake(log_file, marker, tabs_stdout, main_stdout="main ok"):
    """Build a fake bsk that logs argv and answers the tab list.

    Any call other than tab list touches marker and prints
    main_stdout, so a test can prove whether the main command ran.
    """
    return make_fake(
        "#!/bin/sh\n"
        f'printf "%s\\n" "$*" >> "{log_file}"\n'
        'if [ "$1" = "tab" ] && [ "$2" = "list" ]; then\n'
        f"  printf '%s\\n' '{tabs_stdout}'\n"
        "  exit 0\n"
        "fi\n"
        f'touch "{marker}"\n'
        f"printf '%s\\n' '{main_stdout}'\n"
        "exit 0\n"
    )


class ProxyServer:
    """Run the proxy on a free port and talk HTTP to it."""

    def __init__(self, env, fake_bsk=None):
        """Store the environment and the optional fake bsk path."""
        self.env = {**os.environ, **env}
        self.env.setdefault("BSK_PROXY_PORT", "0")
        self.proc = None
        self.port = None
        self.fake = fake_bsk

    def __enter__(self):
        """Start the proxy and wait until it prints its port."""
        if self.fake:
            self.env["BSK_PROXY_BSK"] = str(self.fake)
        self.proc = subprocess.Popen(
            [sys.executable, str(PYPROXY)],
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        # The proxy prints its bound port once it is listening, so a
        # test never sleeps a fixed amount waiting for a guessed port.
        deadline = time.time() + 10
        while time.time() < deadline:
            line = self.proc.stdout.readline()
            if not line:
                break
            if line.startswith("listening on "):
                self.port = int(line.strip().rsplit(":", 1)[1])
                break
        if not self.port:
            err = (
                self.proc.stderr.read() if self.proc.poll() is not None else ""
            )
            raise RuntimeError(f"proxy did not start: {err}")
        return self

    def __exit__(self, *exc):
        """Stop the proxy process and close its pipes."""
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait(timeout=5)
        for stream in (self.proc.stdout, self.proc.stderr):
            if stream:
                stream.close()

    def request(self, method, path, body=None, token="t" * 24):
        """Send one HTTP request and decode its JSON reply."""
        conn = http.client.HTTPConnection(
            "127.0.0.1",
            self.port,
            timeout=10,
        )
        headers = {
            "Content-Type": "application/json",
            "Connection": "close",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        payload = json.dumps(body).encode() if body is not None else None
        conn.request(method, path, body=payload, headers=headers)
        resp = conn.getresponse()
        raw = resp.read()
        conn.close()
        try:
            return resp.status, json.loads(raw)
        except json.JSONDecodeError:
            return resp.status, {"raw": raw.decode("utf-8", "replace")}

    def get_json(self, path, **kw):
        """Send a GET request and return its JSON body."""
        return self.request("GET", path, **kw)[1]

    def post_json(self, body, token="t" * 24):
        """Send a POST request to the command endpoint."""
        return self.request("POST", "/", body=body, token=token)


class AuthTest(unittest.TestCase):
    """Check health, authentication and startup validation."""

    def test_health_answers_without_auth(self):
        """Answer /health without a token."""
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}) as srv:
            body = srv.get_json("/health", token=None)
            self.assertEqual(body["status"], "ok")
            self.assertIn("bsk", body)
            self.assertIn("port", body)

    def test_post_without_token_is_rejected(self):
        """Reject a POST that carries no bearer token."""
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}) as srv:
            code, body = srv.post_json(
                {"command": "status"},
                token=None,
            )
            self.assertEqual(code, 401)
            self.assertIn("error", body)

    def test_wrong_token_is_rejected(self):
        """Reject a POST with the wrong bearer token."""
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}) as srv:
            code, _ = srv.post_json(
                {"command": "status"},
                token="x" * 24,
            )
            self.assertEqual(code, 401)

    def test_proxy_refuses_to_start_without_a_token(self):
        """Refuse to start when the token is empty."""
        proc = subprocess.run(
            [sys.executable, str(PYPROXY)],
            env={
                **os.environ,
                "BSK_PROXY_TOKEN": "",
                "BSK_PROXY_PORT": "0",
            },
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("BSK_PROXY_TOKEN", proc.stderr)

    def test_proxy_refuses_a_short_token(self):
        """Refuse to start when the token is too short."""
        proc = subprocess.run(
            [sys.executable, str(PYPROXY)],
            env={
                **os.environ,
                "BSK_PROXY_TOKEN": "short",
                "BSK_PROXY_PORT": "0",
            },
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertNotEqual(proc.returncode, 0)


class TabPreflightTest(unittest.TestCase):
    """Check task-tab ownership before a targeted command runs."""

    def test_an_owned_agent_tab_runs_preflight_then_the_command(self):
        """Run the ownership check first, then the command."""
        work = Path(tempfile.mkdtemp())
        calls = work / "calls.log"
        marker = work / "ran"
        fake = make_tab_fake(
            calls,
            marker,
            '{"tabs":[{"tab_id":9,"scope":"agent"}]}',
        )
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=fake,
        ) as srv:
            code, body = srv.post_json(
                {"command": "observe", "sessionId": "s1", "tabId": 9}
            )
            self.assertEqual(code, 200)
            self.assertTrue(body["ok"])
            self.assertIn("main ok", body["stdout"])
        self.assertEqual(
            calls.read_text().splitlines(),
            [
                "tab list --session s1 --scope agent --json",
                "observe --session s1 --tab-id 9",
            ],
        )
        self.assertTrue(marker.exists())

    def test_a_user_or_foreign_tab_is_refused_and_never_runs(self):
        """Return 403 tab_not_owned for a foreign or user tab."""
        tab_lists = (
            '{"tabs":[{"tab_id":9,"scope":"user"}]}',
            '{"tabs":[{"tab_id":7,"scope":"agent"}]}',
            '{"tabs":[]}',
        )
        for tabs in tab_lists:
            work = Path(tempfile.mkdtemp())
            calls = work / "calls.log"
            marker = work / "ran"
            fake = make_tab_fake(calls, marker, tabs)
            with (
                self.subTest(tabs=tabs),
                ProxyServer(
                    {"BSK_PROXY_TOKEN": "t" * 24},
                    fake_bsk=fake,
                ) as srv,
            ):
                code, body = srv.post_json(
                    {
                        "command": "click",
                        "sessionId": "s1",
                        "tabId": 9,
                        "selector": "#a",
                    }
                )
                self.assertEqual(code, 403)
                self.assertFalse(body["ok"])
                self.assertEqual(body["errorCode"], "tab_not_owned")
                self.assertTrue(body["requestId"])
            self.assertEqual(
                calls.read_text().splitlines(),
                ["tab list --session s1 --scope agent --json"],
            )
            self.assertFalse(marker.exists(), "the main command ran")

    def test_a_preflight_failure_propagates_and_never_runs(self):
        """Forward bsk's error when the ownership check itself fails."""
        work = Path(tempfile.mkdtemp())
        calls = work / "calls.log"
        marker = work / "ran"
        fake = make_fake(
            "#!/bin/sh\n"
            f'printf "%s\\n" "$*" >> "{calls}"\n'
            'if [ "$1" = "tab" ] && [ "$2" = "list" ]; then\n'
            "  echo 'daemon unreachable' >&2\n"
            "  exit 1\n"
            "fi\n"
            f'touch "{marker}"\n'
            "printf '%s\\n' main ok\n"
            "exit 0\n"
        )
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=fake,
        ) as srv:
            code, body = srv.post_json(
                {"command": "sync", "sessionId": "s1", "tabId": 9}
            )
            self.assertEqual(code, 200)
            self.assertFalse(body["ok"])
            self.assertEqual(body["errorCode"], "bsk_failed")
            self.assertIn("daemon unreachable", body["error"])
            self.assertTrue(body["requestId"])
        self.assertEqual(
            calls.read_text().splitlines(),
            ["tab list --session s1 --scope agent --json"],
        )
        self.assertFalse(marker.exists(), "the main command ran")

    def test_borrow_and_calls_without_a_tab_id_skip_the_preflight(self):
        """Never preflight borrow, a plain command or an ignored id."""
        cases = (
            (
                "tab borrow",
                {"command": "tab borrow", "sessionId": "s1", "tabId": 7},
                ["tab borrow 7 --session s1 --json"],
            ),
            (
                "sync without tabId",
                {"command": "sync", "sessionId": "s1"},
                ["cooperate sync --json --session s1"],
            ),
            (
                "status with ignored tabId",
                {"command": "status", "tabId": 9},
                ["status"],
            ),
        )
        for name, body, expected in cases:
            work = Path(tempfile.mkdtemp())
            calls = work / "calls.log"
            marker = work / "ran"
            fake = make_tab_fake(calls, marker, '{"tabs":[]}')
            with (
                self.subTest(name=name),
                ProxyServer(
                    {"BSK_PROXY_TOKEN": "t" * 24},
                    fake_bsk=fake,
                ) as srv,
            ):
                code, reply = srv.post_json(body)
                self.assertEqual(code, 200)
                self.assertTrue(reply["ok"])
            self.assertEqual(calls.read_text().splitlines(), expected)
            self.assertTrue(marker.exists())


if __name__ == "__main__":
    unittest.main()
