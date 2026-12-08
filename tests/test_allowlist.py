"""Tests for the command allowlist: refusals, argument validation, argv shape."""

import importlib.util
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def load_module():
    spec = importlib.util.spec_from_file_location("bsk_pyproxy", REPO / "bsk-pyproxy.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["bsk_pyproxy"] = module
    spec.loader.exec_module(module)
    return module


proxy = load_module()


class AllowlistTest(unittest.TestCase):
    def test_unknown_command_is_refused(self):
        with self.assertRaises(proxy.BadRequest) as ctx:
            proxy.build_argv("rm -rf /", {})
        self.assertIn("unknown command", str(ctx.exception))

    def test_open_requires_url(self):
        with self.assertRaises(proxy.BadRequest) as ctx:
            proxy.build_argv("open", {"noFocus": 1})
        self.assertEqual(str(ctx.exception), "'url' is required")

    def test_open_builds_the_expected_argv(self):
        argv = proxy.build_argv(
            "open",
            {"url": "https://example.com", "noFocus": 1, "scope": "s1", "browser": "abc"},
        )
        self.assertEqual(
            argv,
            ["--scope", "s1", "open", "https://example.com", "--no-focus", "--browser", "abc"],
        )

    def test_open_without_scope_puts_url_first(self):
        argv = proxy.build_argv("open", {"url": "https://example.com"})
        self.assertEqual(argv, ["open", "https://example.com"])

    def test_navigate_passes_context_and_observation(self):
        argv = proxy.build_argv("navigate", {"url": "u", "context": "c", "observation": "o"})
        self.assertEqual(argv, ["navigate", "u", "--context", "c", "--observation", "o"])

    def test_close_session_requires_session_id(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("close session", {})
        self.assertEqual(proxy.build_argv("close session", {"sessionId": "s"}), ["close", "--session", "s"])

    def test_logs_caps_the_line_count(self):
        argv = proxy.build_argv("logs", {"lines": 9999})
        self.assertEqual(argv, ["logs", "--lines", "200"])

    def test_logs_rejects_a_non_numeric_count(self):
        with self.assertRaises(ValueError):
            proxy.build_argv("logs", {"lines": "many"})

    def test_click_requires_selector(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("click", {"sessionId": "s"})

    def test_fill_requires_a_value_even_when_empty(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("fill", {"sessionId": "s", "selector": "x"})
        self.assertEqual(
            proxy.build_argv("fill", {"sessionId": "s", "selector": "x", "value": ""}),
            ["fill", "--session", "s", "--selector", "x", "--value", ""],
        )

    def test_no_command_accepts_a_shell_metacharacter_as_a_command(self):
        for name in ("open; rm -rf /", "$(id)", "`id`", "status\nrm"):
            with self.assertRaises(proxy.BadRequest):
                proxy.build_argv(name, {"url": "x"})


if __name__ == "__main__":
    unittest.main()
