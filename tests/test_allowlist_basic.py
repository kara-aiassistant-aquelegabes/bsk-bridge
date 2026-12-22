"""Allowlist tests for basic commands and argument validation."""

import unittest

from bsk_bridge.commands import build_argv
from bsk_bridge.validation import BadRequestError


class BasicAllowlistTest(unittest.TestCase):
    """Check alias-free builders for the core command family."""

    def test_unknown_command_is_refused(self):
        """Reject a command outside the allowlist."""
        with self.assertRaises(BadRequestError) as ctx:
            build_argv("rm -rf /", {})
        self.assertIn("unknown command", str(ctx.exception))

    def test_open_requires_url(self):
        """Refuse open without a URL."""
        with self.assertRaises(BadRequestError) as ctx:
            build_argv("open", {"noFocus": 1})
        self.assertEqual(str(ctx.exception), "'url' is required")

    def test_open_builds_the_expected_argv(self):
        """Build the open argv with every option in order."""
        argv = build_argv(
            "open",
            {
                "url": "https://example.com",
                "noFocus": 1,
                "scope": "s1",
                "browser": "abc",
            },
        )
        self.assertEqual(
            argv,
            [
                "--scope",
                "s1",
                "open",
                "https://example.com",
                "--no-focus",
                "--browser",
                "abc",
            ],
        )

    def test_open_without_scope_puts_url_first(self):
        """Start the argv with open when no scope is given."""
        argv = build_argv("open", {"url": "https://example.com"})
        self.assertEqual(argv, ["open", "https://example.com"])

    def test_navigate_passes_context_and_observation(self):
        """Forward context and observation to navigate."""
        argv = build_argv(
            "navigate",
            {"url": "u", "context": "c", "observation": "o"},
        )
        self.assertEqual(
            argv,
            ["navigate", "u", "--context", "c", "--observation", "o"],
        )

    def test_close_session_requires_session_id(self):
        """Require a session id for close session."""
        with self.assertRaises(BadRequestError):
            build_argv("close session", {})
        self.assertEqual(
            build_argv("close session", {"sessionId": "s"}),
            ["close", "--session", "s"],
        )

    def test_logs_caps_the_line_count(self):
        """Cap the requested log lines at 200."""
        argv = build_argv("logs", {"lines": 9999})
        self.assertEqual(argv, ["logs", "--lines", "200"])

    def test_logs_rejects_a_non_numeric_count(self):
        """Raise ValueError for a non-numeric line count."""
        with self.assertRaises(ValueError):
            build_argv("logs", {"lines": "many"})

    def test_click_requires_selector(self):
        """Refuse click without a selector or ref."""
        with self.assertRaises(BadRequestError):
            build_argv("click", {"sessionId": "s"})

    def test_fill_requires_a_value_even_when_empty(self):
        """Require the value key but accept an empty string."""
        with self.assertRaises(BadRequestError):
            build_argv("fill", {"sessionId": "s", "selector": "x"})
        self.assertEqual(
            build_argv(
                "fill",
                {"sessionId": "s", "selector": "x", "value": ""},
            ),
            ["fill", "--session", "s", "--selector", "x", "--value", ""],
        )

    def test_no_command_accepts_a_shell_metacharacter_as_a_command(self):
        """Refuse a command name that carries shell punctuation."""
        for name in ("open; rm -rf /", "$(id)", "`id`", "status\nrm"):
            with self.assertRaises(BadRequestError):
                build_argv(name, {"url": "x"})

    def test_open_can_ask_for_the_json_envelope(self):
        """Pass --json and --compact through open."""
        argv = build_argv("open", {"url": "u", "json": 1, "compact": 1})
        self.assertEqual(argv, ["open", "u", "--json", "--compact"])

    def test_open_forwards_session_id_after_the_other_flags(self):
        """Forward --session after the open flags and before JSON."""
        argv = build_argv(
            "open",
            {
                "url": "https://example.com",
                "scope": "s1",
                "noFocus": 1,
                "incognito": 1,
                "browser": "abc",
                "sessionId": "sess-1",
                "json": 1,
                "compact": 1,
            },
        )
        self.assertEqual(
            argv,
            [
                "--scope",
                "s1",
                "open",
                "https://example.com",
                "--no-focus",
                "--incognito",
                "--browser",
                "abc",
                "--session",
                "sess-1",
                "--json",
                "--compact",
            ],
        )

    def test_open_without_session_id_keeps_the_argv_unchanged(self):
        """Keep the open argv identical when no sessionId is given."""
        argv = build_argv(
            "open",
            {"url": "https://example.com", "browser": "abc"},
        )
        self.assertEqual(
            argv,
            ["open", "https://example.com", "--browser", "abc"],
        )

    def test_open_refuses_about_blank(self):
        """Refuse about:blank and point at session start for a borrow."""
        for url in ("about:blank", "ABOUT:BLANK", "about:blank#section"):
            with self.subTest(url=url):
                with self.assertRaises(BadRequestError) as ctx:
                    build_argv("open", {"url": url})
                message = str(ctx.exception)
                self.assertIn("session start", message)
                self.assertIn("tab borrow", message)

    def test_session_start_defaults_to_json_only(self):
        """Keep the session start argv minimal without options."""
        self.assertEqual(
            build_argv("session start", {}),
            ["session", "start", "--json"],
        )

    def test_session_start_forwards_browser_scope_incognito_and_no_focus(self):
        """Forward the session start options in bsk order."""
        argv = build_argv(
            "session start",
            {
                "browser": "abc",
                "scope": "s1",
                "incognito": 1,
                "noFocus": 1,
            },
        )
        self.assertEqual(
            argv,
            [
                "session",
                "start",
                "--browser",
                "abc",
                "--scope",
                "s1",
                "--incognito",
                "--no-focus",
                "--json",
            ],
        )

    def test_session_start_omits_false_flags_and_refuses_flag_values(self):
        """Omit false booleans and refuse flag-shaped options."""
        argv = build_argv(
            "session start",
            {"incognito": 0, "noFocus": False, "scope": "s1"},
        )
        self.assertEqual(argv, ["session", "start", "--scope", "s1", "--json"])
        for field in ("browser", "scope"):
            with (
                self.subTest(field=field),
                self.assertRaises(BadRequestError),
            ):
                build_argv("session start", {field: "--flag"})

    def test_sync_can_ask_for_a_compact_delta(self):
        """Pass --json and --compact through sync."""
        argv = build_argv("sync", {"sessionId": "s1", "compact": 1})
        self.assertEqual(
            argv,
            ["cooperate", "sync", "--json", "--session", "s1", "--compact"],
        )

    def test_read_builds_the_expected_argv(self):
        """Forward structured fields as compact JSON."""
        argv = build_argv(
            "read",
            {
                "sessionId": "s1",
                "selector": "#x",
                "fields": [{"key": "text", "read": "text"}],
            },
        )
        self.assertEqual(
            argv,
            [
                "read",
                "--session",
                "s1",
                "--selector",
                "#x",
                "--fields-json",
                '[{"key":"text","read":"text"}]',
            ],
        )

    def test_read_accepts_fields_as_json_text(self):
        """Accept fields already encoded as JSON text."""
        argv = build_argv(
            "read",
            {
                "sessionId": "s1",
                "fields": '[{"key":"a","read":"text"}]',
            },
        )
        self.assertIn("--fields-json", argv)
        self.assertIn('[{"key":"a","read":"text"}]', argv)

    def test_read_refuses_malformed_fields_json(self):
        """Reject malformed fields JSON before child startup."""
        with self.assertRaises(BadRequestError):
            build_argv("read", {"sessionId": "s1", "fields": "{not json"})

    def test_read_refuses_a_selector_and_a_ref_together(self):
        """Refuse read when both selector and ref are given."""
        with self.assertRaises(BadRequestError):
            build_argv(
                "read",
                {"sessionId": "s1", "selector": "#x", "ref": "@e1"},
            )

    def test_read_requires_a_session(self):
        """Require a session for read."""
        with self.assertRaises(BadRequestError):
            build_argv("read", {"selector": "#x"})

    def test_a_value_that_looks_like_a_flag_is_refused(self):
        """Refuse flag-shaped values in positional-looking fields."""
        cases = (
            ("read", "selector", "--out=x"),
            ("read", "ref", "-e1"),
            ("debug request", "pointer", "-x"),
            ("debug start", "name", "--force"),
            ("extract table", "selector", "-t"),
        )
        for command, field, value in cases:
            body = {"sessionId": "s1", "requestId": "r1", field: value}
            with self.assertRaises(BadRequestError):
                build_argv(command, body)

    def test_a_session_id_must_not_look_like_a_flag(self):
        """Refuse a session id outside the strict pattern."""
        for bad in ("-s", "s 1", "s;1", ""):
            with self.assertRaises(BadRequestError):
                build_argv("debug stop", {"sessionId": bad})


if __name__ == "__main__":
    unittest.main()
