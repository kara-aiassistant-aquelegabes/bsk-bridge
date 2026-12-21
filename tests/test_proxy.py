"""Tests for the bsk bridge proxy: auth, health and startup."""

import http.client
import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PYPROXY = REPO / "bsk-pyproxy.py"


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


if __name__ == "__main__":
    unittest.main()
