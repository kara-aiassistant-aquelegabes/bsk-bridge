"""Allowlist tests for tab borrow and tab return."""

import unittest

from bsk_bridge.commands import build_argv
from bsk_bridge.validation import BadRequestError


class TabAllowlistTest(unittest.TestCase):
    """Check tab borrow and return builders and their boundaries."""

    def test_tab_borrow_builds_the_expected_argv(self):
        """Build tab borrow with a JSON reply."""
        self.assertEqual(
            build_argv(
                "tab borrow",
                {"sessionId": "s1", "tabId": 42},
            ),
            [
                "tab",
                "borrow",
                "42",
                "--session",
                "s1",
                "--json",
            ],
        )
        self.assertEqual(
            build_argv(
                "tab borrow",
                {"sessionId": "s1", "tabId": "42"},
            ),
            [
                "tab",
                "borrow",
                "42",
                "--session",
                "s1",
                "--json",
            ],
        )

    def test_tab_borrow_accepts_a_bounded_timeout(self):
        """Forward a confirmation timeout inside the allowed range."""
        self.assertEqual(
            build_argv(
                "tab borrow",
                {"sessionId": "s1", "tabId": 42, "timeoutMs": 5000},
            ),
            [
                "tab",
                "borrow",
                "42",
                "--session",
                "s1",
                "--timeout",
                "5000ms",
                "--json",
            ],
        )
        self.assertIn(
            "90000ms",
            build_argv(
                "tab borrow",
                {"sessionId": "s1", "tabId": 42, "timeoutMs": 90000},
            ),
        )
        for bad in (0, -1, 90001, "soon"):
            with self.assertRaises(BadRequestError):
                build_argv(
                    "tab borrow",
                    {"sessionId": "s1", "tabId": 42, "timeoutMs": bad},
                )

    def test_tab_borrow_validates_the_tab_id(self):
        """Refuse a tab id that is not a positive 64-bit integer."""
        bad_ids = (None, "", 0, -5, "01", "abc", 1.5, True, "--x", 2**63)
        for bad in bad_ids:
            with self.assertRaises(BadRequestError):
                build_argv(
                    "tab borrow",
                    {"sessionId": "s1", "tabId": bad},
                )

    def test_tab_borrow_requires_a_session(self):
        """Require a valid session id for tab borrow."""
        with self.assertRaises(BadRequestError):
            build_argv("tab borrow", {"tabId": 42})
        with self.assertRaises(BadRequestError):
            build_argv("tab borrow", {"tabId": 42, "sessionId": "-s"})

    def test_tab_commands_ignore_confirmation_bypass_fields(self):
        """Never forward a confirmation bypass to bsk."""
        argv = build_argv(
            "tab borrow",
            {
                "sessionId": "s1",
                "tabId": 7,
                "noConfirm": 1,
                "no-confirm": 1,
                "confirm": False,
            },
        )
        self.assertEqual(
            argv,
            ["tab", "borrow", "7", "--session", "s1", "--json"],
        )
        self.assertNotIn("--no-confirm", argv)
        self.assertNotIn("--confirm", argv)

    def test_tab_return_builds_the_expected_argv(self):
        """Build tab return with a JSON reply."""
        self.assertEqual(
            build_argv(
                "tab return",
                {"sessionId": "s1", "tabId": 42},
            ),
            [
                "tab",
                "return",
                "42",
                "--session",
                "s1",
                "--json",
            ],
        )
        self.assertEqual(
            build_argv(
                "tab return",
                {"sessionId": "s1", "tabId": "42"},
            ),
            [
                "tab",
                "return",
                "42",
                "--session",
                "s1",
                "--json",
            ],
        )

    def test_tab_return_validates_ids(self):
        """Refuse an invalid tab id or a missing session."""
        for bad in (None, "", 0, -1, "01", "abc", 1.5, True, 2**63):
            with self.assertRaises(BadRequestError):
                build_argv(
                    "tab return",
                    {"sessionId": "s1", "tabId": bad},
                )
        with self.assertRaises(BadRequestError):
            build_argv("tab return", {"tabId": 42})


if __name__ == "__main__":
    unittest.main()
