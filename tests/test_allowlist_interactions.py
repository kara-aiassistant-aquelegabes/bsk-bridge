"""Command allowlist tests for refs, dialogs, sessions and scopes."""

import unittest

from bsk_bridge.commands import build_argv
from bsk_bridge.validation import BadRequestError


class InteractionAllowlistTest(unittest.TestCase):
    """Check reference, dialog and recovery command builders."""

    def test_click_accepts_a_reference_instead_of_a_selector(self):
        """Accept a VOM reference for click."""
        self.assertEqual(
            build_argv("click", {"sessionId": "s1", "ref": "@e7"}),
            ["click", "--session", "s1", "--ref", "@e7"],
        )
        self.assertEqual(
            build_argv("click", {"sessionId": "s1", "ref": "e7"}),
            ["click", "--session", "s1", "--ref", "e7"],
        )

    def test_click_requires_exactly_one_target(self):
        """Refuse click with both targets or an invalid ref."""
        with self.assertRaises(BadRequestError):
            build_argv(
                "click",
                {"sessionId": "s1", "selector": "#a", "ref": "@e1"},
            )
        with self.assertRaises(BadRequestError):
            build_argv("click", {"sessionId": "s1", "ref": "#not-a-ref"})
        with self.assertRaises(BadRequestError):
            build_argv("click", {"sessionId": "s1", "ref": "--ref"})

    def test_fill_accepts_a_reference(self):
        """Accept a VOM reference for fill."""
        self.assertEqual(
            build_argv(
                "fill",
                {"sessionId": "s1", "ref": "@e2", "value": "ok"},
            ),
            ["fill", "--session", "s1", "--ref", "@e2", "--value", "ok"],
        )

    def test_click_and_fill_forward_context_expectations_and_json(self):
        """Forward context, expect and json for click and fill."""
        argv = build_argv(
            "click",
            {
                "sessionId": "s1",
                "ref": "@e3",
                "contextId": "ctx-1",
                "expect": [
                    {"target": "#price", "field": "text", "equals": "$10"}
                ],
                "json": 1,
            },
        )
        self.assertEqual(
            argv,
            [
                "click",
                "--session",
                "s1",
                "--ref",
                "@e3",
                "--context",
                "ctx-1",
                "--expect",
                '[{"target":"#price","field":"text","equals":"$10"}]',
                "--json",
            ],
        )
        fill = build_argv(
            "fill",
            {
                "sessionId": "s1",
                "selector": "#name",
                "value": "x",
                "contextId": "ctx-1",
            },
        )
        self.assertEqual(
            fill,
            [
                "fill",
                "--session",
                "s1",
                "--selector",
                "#name",
                "--value",
                "x",
                "--context",
                "ctx-1",
            ],
        )

    def test_read_accepts_bounds_and_context(self):
        """Forward maxNodes, timeoutMs and context to read."""
        argv = build_argv(
            "read",
            {
                "sessionId": "s1",
                "selector": ".row",
                "maxNodes": 50,
                "timeoutMs": 500,
                "contextId": "ctx-1",
            },
        )
        self.assertEqual(
            argv,
            [
                "read",
                "--session",
                "s1",
                "--selector",
                ".row",
                "--max-nodes",
                "50",
                "--timeout-ms",
                "500",
                "--context",
                "ctx-1",
            ],
        )
        with self.assertRaises(BadRequestError):
            build_argv("read", {"sessionId": "s1", "maxNodes": 0})

    def test_dialog_commands_build_the_expected_argv(self):
        """Build dialog status, accept and dismiss commands."""
        self.assertEqual(
            build_argv("dialog status", {"sessionId": "s1"}),
            ["dialog", "status", "--session", "s1", "--json"],
        )
        self.assertEqual(
            build_argv(
                "dialog accept",
                {"sessionId": "s1", "dialogId": "d1"},
            ),
            ["dialog", "accept", "d1", "--session", "s1", "--json"],
        )
        self.assertEqual(
            build_argv(
                "dialog accept",
                {"sessionId": "s1", "dialogId": "d1", "text": ""},
            ),
            [
                "dialog",
                "accept",
                "d1",
                "--session",
                "s1",
                "--text",
                "",
                "--json",
            ],
        )
        self.assertEqual(
            build_argv(
                "dialog dismiss",
                {"sessionId": "s1", "dialogId": "d1"},
            ),
            ["dialog", "dismiss", "d1", "--session", "s1", "--json"],
        )

    def test_operation_commands_build_the_expected_argv(self):
        """Build operation await and cancel commands."""
        self.assertEqual(
            build_argv(
                "operation await",
                {"sessionId": "s1", "operationId": "op-1"},
            ),
            ["operation", "await", "op-1", "--session", "s1", "--json"],
        )
        self.assertEqual(
            build_argv(
                "operation await",
                {
                    "sessionId": "s1",
                    "operationId": "op-1",
                    "waitMs": 5000,
                },
            ),
            [
                "operation",
                "await",
                "op-1",
                "--session",
                "s1",
                "--wait-ms",
                "5000",
                "--json",
            ],
        )
        self.assertEqual(
            build_argv(
                "operation cancel",
                {"sessionId": "s1", "operationId": "op-1"},
            ),
            ["operation", "cancel", "op-1", "--session", "s1", "--json"],
        )
        for bad in (-1, 60001, "soon"):
            with self.assertRaises(BadRequestError):
                build_argv(
                    "operation await",
                    {
                        "sessionId": "s1",
                        "operationId": "op-1",
                        "waitMs": bad,
                    },
                )

    def test_dialog_and_operation_ids_are_validated(self):
        """Refuse malformed dialog, operation and text values."""
        for command, field in (
            ("dialog accept", "dialogId"),
            ("dialog dismiss", "dialogId"),
            ("operation await", "operationId"),
            ("operation cancel", "operationId"),
        ):
            with self.assertRaises(BadRequestError):
                build_argv(command, {"sessionId": "s1", field: "-x"})
        with self.assertRaises(BadRequestError):
            build_argv(
                "dialog accept",
                {"sessionId": "s1", "dialogId": "d1", "text": "--x"},
            )
        with self.assertRaises(BadRequestError):
            build_argv("dialog status", {"sessionId": "-sessions"})

    def test_json_can_be_requested_on_listing_commands(self):
        """Pass --json to listing commands when requested."""
        self.assertEqual(build_argv("browsers", {}), ["browsers"])
        self.assertEqual(
            build_argv("browsers", {"json": 1}),
            ["browsers", "--json"],
        )
        self.assertEqual(
            build_argv("session list", {"json": 1}),
            ["session", "list", "--json"],
        )
        self.assertEqual(
            build_argv("tabs", {"sessionId": "s1", "json": 1}),
            ["tab", "list", "--session", "s1", "--json"],
        )
        self.assertEqual(
            build_argv("status", {"json": 1}),
            ["status", "--json"],
        )
        self.assertEqual(
            build_argv("doctor", {"json": 1}),
            ["doctor", "--json"],
        )

    def test_close_accepts_a_scope_but_not_both_identifiers(self):
        """Accept one close target and refuse both."""
        self.assertEqual(
            build_argv("close", {"scope": "run-1"}),
            ["close", "--scope", "run-1"],
        )
        self.assertEqual(
            build_argv("close", {"sessionId": "s1"}),
            ["close", "--session", "s1"],
        )
        with self.assertRaises(BadRequestError):
            build_argv("close", {"sessionId": "s1", "scope": "run-1"})
        with self.assertRaises(BadRequestError):
            build_argv("close", {"scope": "--all"})

    def test_session_stop_validates_the_session(self):
        """Validate the session id for session stop."""
        self.assertEqual(
            build_argv("session stop", {"sessionId": "s1"}),
            ["session", "stop", "s1"],
        )
        with self.assertRaises(BadRequestError):
            build_argv("session stop", {"sessionId": "--all"})

    def test_open_and_navigate_refuse_flag_shaped_values(self):
        """Refuse flag-shaped URL, scope and context values."""
        with self.assertRaises(BadRequestError):
            build_argv("open", {"url": "--browser"})
        with self.assertRaises(BadRequestError):
            build_argv(
                "open",
                {"url": "https://example.com", "scope": "--scope"},
            )
        with self.assertRaises(BadRequestError):
            build_argv(
                "navigate",
                {"url": "https://example.com", "context": "-c"},
            )


if __name__ == "__main__":
    unittest.main()
