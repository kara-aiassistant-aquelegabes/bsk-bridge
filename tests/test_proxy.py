"""Tests for the bsk bridge proxy: auth, allowlist and argv construction."""

import http.client
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PYPROXY = REPO / "bsk-pyproxy.py"


class ProxyServer:
    """Run the proxy in a subprocess on a free port and talk HTTP to it."""

    def __init__(self, env, fake_bsk=None):
        self.env = {**os.environ, **env}
        self.env.setdefault("BSK_PROXY_PORT", "0")
        self.proc = None
        self.port = None
        self.fake = fake_bsk

    def __enter__(self):
        if self.fake:
            self.env["BSK_PROXY_BSK"] = str(self.fake)
        self.proc = subprocess.Popen(
            [sys.executable, str(PYPROXY)],
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        # The proxy prints the bound port on stdout once it is listening, so a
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
            err = self.proc.stderr.read() if self.proc.poll() is not None else ""
            raise RuntimeError(f"proxy did not start: {err}")
        return self

    def __exit__(self, *exc):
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
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Content-Type": "application/json", "Connection": "close"}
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
        return self.request("GET", path, **kw)[1]

    def post_json(self, body, token="t" * 24):
        return self.request("POST", "/", body=body, token=token)


class AuthTest(unittest.TestCase):
    def test_health_answers_without_auth(self):
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}) as srv:
            body = srv.get_json("/health", token=None)
            self.assertEqual(body["status"], "ok")
            self.assertIn("bsk", body)
            self.assertIn("port", body)

    def test_post_without_token_is_rejected(self):
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}) as srv:
            code, body = srv.post_json({"command": "status"}, token=None)
            self.assertEqual(code, 401)
            self.assertIn("error", body)

    def test_wrong_token_is_rejected(self):
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}) as srv:
            code, _ = srv.post_json({"command": "status"}, token="x" * 24)
            self.assertEqual(code, 401)

    def test_proxy_refuses_to_start_without_a_token(self):
        proc = subprocess.run(
            [sys.executable, str(PYPROXY)],
            env={**os.environ, "BSK_PROXY_TOKEN": "", "BSK_PROXY_PORT": "0"},
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("BSK_PROXY_TOKEN", proc.stderr)

    def test_proxy_refuses_a_short_token(self):
        proc = subprocess.run(
            [sys.executable, str(PYPROXY)],
            env={**os.environ, "BSK_PROXY_TOKEN": "short", "BSK_PROXY_PORT": "0"},
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertNotEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
