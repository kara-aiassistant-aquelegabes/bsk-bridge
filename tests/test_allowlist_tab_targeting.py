"""Allowlist tests for task-tab targeting with tabId."""

import unittest

from bsk_bridge.commands import TAB_TARGETED_COMMANDS, build_argv
from bsk_bridge.validation import (
    BadRequestError,
    optional_tab_id,
    tab_args,
)

# One case per targeted command: command, body without tabId, the
# argv without it and the argv with tabId 9 inserted after --session.
TAB_CASES = (
    (
        "sync",
        {"sessionId": "s1", "compact": 1},
        ["cooperate", "sync", "--json", "--session", "s1", "--compact"],
        [
            "cooperate",
            "sync",
            "--json",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--compact",
        ],
    ),
    (
        "observe",
        {"sessionId": "s1"},
        ["observe", "--session", "s1"],
        ["observe", "--session", "s1", "--tab-id", "9"],
    ),
    (
        "navigate",
        {"url": "https://example.com", "sessionId": "s1", "context": "c"},
        [
            "navigate",
            "https://example.com",
            "--session",
            "s1",
            "--context",
            "c",
        ],
        [
            "navigate",
            "https://example.com",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--context",
            "c",
        ],
    ),
    (
        "screenshot",
        {"sessionId": "s1", "fullPage": 1},
        ["screenshot", "--session", "s1", "--full-page"],
        [
            "screenshot",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--full-page",
        ],
    ),
    (
        "click",
        {"sessionId": "s1", "selector": "#a"},
        ["click", "--session", "s1", "--selector", "#a"],
        [
            "click",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--selector",
            "#a",
        ],
    ),
    (
        "fill",
        {"sessionId": "s1", "selector": "#a", "value": "v"},
        ["fill", "--session", "s1", "--selector", "#a", "--value", "v"],
        [
            "fill",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--selector",
            "#a",
            "--value",
            "v",
        ],
    ),
    (
        "press",
        {"sessionId": "s1", "key": "Escape"},
        ["press", "Escape", "--session", "s1"],
        ["press", "Escape", "--session", "s1", "--tab-id", "9"],
    ),
    (
        "wheel",
        {"sessionId": "s1", "selector": "#grid", "deltaY": 600},
        [
            "wheel",
            "--session",
            "s1",
            "--selector",
            "#grid",
            "--delta-y",
            "600",
        ],
        [
            "wheel",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--selector",
            "#grid",
            "--delta-y",
            "600",
        ],
    ),
    (
        "read",
        {"sessionId": "s1", "selector": ".row"},
        ["read", "--session", "s1", "--selector", ".row"],
        [
            "read",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--selector",
            ".row",
        ],
    ),
    (
        "extract discover",
        {"sessionId": "s1"},
        ["extract", "discover", "--session", "s1"],
        ["extract", "discover", "--session", "s1", "--tab-id", "9"],
    ),
    (
        "extract table",
        {"sessionId": "s1", "selector": "#a"},
        [
            "extract",
            "table",
            "--session",
            "s1",
            "--selector",
            "#a",
            "--format",
            "json",
        ],
        [
            "extract",
            "table",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--selector",
            "#a",
            "--format",
            "json",
        ],
    ),
    (
        "debug start",
        {"sessionId": "s1", "name": "checkout"},
        ["debug", "start", "--session", "s1", "--name", "checkout"],
        [
            "debug",
            "start",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--name",
            "checkout",
        ],
    ),
    (
        "debug requests",
        {"sessionId": "s1", "url": "/api/"},
        ["debug", "requests", "--session", "s1", "--url", "/api/"],
        [
            "debug",
            "requests",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--url",
            "/api/",
        ],
    ),
    (
        "debug request",
        {"sessionId": "s1", "requestId": "r1"},
        ["debug", "request", "r1", "--session", "s1", "--part", "response"],
        [
            "debug",
            "request",
            "r1",
            "--session",
            "s1",
            "--tab-id",
            "9",
            "--part",
            "response",
        ],
    ),
    (
        "debug stop",
        {"sessionId": "s1"},
        ["debug", "stop", "--session", "s1"],
        ["debug", "stop", "--session", "s1", "--tab-id", "9"],
    ),
)

BAD_TAB_IDS = (
    0,
    -5,
    "01",
    "0",
    "-9",
    "abc",
    1.5,
    True,
    "--x",
    2**63,
)


class TabTargetingAllowlistTest(unittest.TestCase):
    """Check tabId forwarding, validation and the targeted set."""

    def test_tab_targeted_commands_is_exactly_the_expected_set(self):
        """Pin the 15 commands that forward --tab-id."""
        expected = frozenset(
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
        self.assertIsInstance(TAB_TARGETED_COMMANDS, frozenset)
        self.assertEqual(TAB_TARGETED_COMMANDS, expected)
        self.assertEqual(len(TAB_TARGETED_COMMANDS), 15)

    def test_each_targeted_command_forwards_a_numeric_tab_id(self):
        """Insert --tab-id after --session for each command."""
        for command, body, _, expected in TAB_CASES:
            with self.subTest(command=command):
                argv = build_argv(command, {"tabId": 9, **body})
                self.assertEqual(argv, expected)

    def test_each_targeted_command_accepts_a_string_tab_id(self):
        """Accept a numeric string tabId and pass the same argv."""
        for command, body, _, expected in TAB_CASES:
            with self.subTest(command=command):
                argv = build_argv(command, {"tabId": "9", **body})
                self.assertEqual(argv, expected)

    def test_each_targeted_command_is_unchanged_without_a_tab_id(self):
        """Keep the argv identical without a tabId."""
        for command, body, expected, _ in TAB_CASES:
            for absent in ({}, {"tabId": None}, {"tabId": ""}):
                with self.subTest(command=command, body=absent):
                    self.assertEqual(
                        build_argv(command, {**absent, **body}),
                        expected,
                    )

    def test_tab_id_validation_rejects_bad_values(self):
        """Refuse a tabId that is not a positive 64-bit integer."""
        for command, body, _, _ in TAB_CASES:
            for bad in BAD_TAB_IDS:
                with (
                    self.subTest(command=command, bad=bad),
                    self.assertRaises(BadRequestError),
                ):
                    build_argv(command, {"tabId": bad, **body})

    def test_tab_id_requires_a_session(self):
        """Refuse tabId without a sessionId on every command."""
        for command, body, _, _ in TAB_CASES:
            without_session = {
                key: value for key, value in body.items() if key != "sessionId"
            }
            without_session["tabId"] = 9
            with self.subTest(command=command):
                with self.assertRaises(BadRequestError) as ctx:
                    build_argv(command, without_session)
                self.assertIn("sessionId", str(ctx.exception))

    def test_commands_without_tab_targeting_ignore_tab_id(self):
        """Never forward --tab-id for commands outside the set."""
        cases = (
            (
                "tab borrow",
                {"sessionId": "s1", "tabId": 9},
                ["tab", "borrow", "9", "--session", "s1", "--json"],
            ),
            (
                "tab return",
                {"sessionId": "s1", "tabId": 9},
                ["tab", "return", "9", "--session", "s1", "--json"],
            ),
            ("status", {"tabId": 9}, ["status"]),
            (
                "open",
                {"url": "https://example.com", "tabId": 9},
                ["open", "https://example.com"],
            ),
            (
                "tabs",
                {"sessionId": "s1", "tabId": 9, "json": 1},
                ["tab", "list", "--session", "s1", "--json"],
            ),
            (
                "dialog status",
                {"sessionId": "s1", "tabId": 9},
                ["dialog", "status", "--session", "s1", "--json"],
            ),
        )
        for command, body, expected in cases:
            with self.subTest(command=command):
                argv = build_argv(command, body)
                self.assertEqual(argv, expected)
                self.assertNotIn("--tab-id", argv)

    def test_validation_helpers_handle_absent_and_present_tab_ids(self):
        """Treat missing or empty tabId as absent in the helpers."""
        self.assertIsNone(optional_tab_id({}))
        self.assertIsNone(optional_tab_id({"tabId": None}))
        self.assertIsNone(optional_tab_id({"tabId": ""}))
        self.assertEqual(optional_tab_id({"tabId": "42"}), 42)
        self.assertEqual(tab_args({}), [])
        self.assertEqual(
            tab_args({"tabId": "42", "sessionId": "s1"}),
            ["--tab-id", "42"],
        )
        with self.assertRaises(BadRequestError):
            tab_args({"tabId": 42})
        with self.assertRaises(BadRequestError):
            tab_args({"tabId": 42, "sessionId": "-s"})


if __name__ == "__main__":
    unittest.main()
