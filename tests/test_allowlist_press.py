"""Allowlist tests for press and fill --no-clear."""

import re
import unittest
from pathlib import Path

from bsk_bridge.commands import ALLOWED_COMMANDS, build_argv
from bsk_bridge.validation import BadRequestError

CLIENT = Path(__file__).resolve().parent.parent / "bsk-client.mjs"


def client_commands() -> list[str]:
    """Read the command names from the client allowlist."""
    text = CLIENT.read_text(encoding="utf-8")
    start = text.index("export const ALLOWED_COMMANDS = Object.freeze([")
    end = text.index("]);", start)
    block = text[start:end]
    return re.findall(r'^  "([^"]+)",$', block, re.MULTILINE)


class PressAllowlistTest(unittest.TestCase):
    """Check the press builder and its validation rules."""

    def test_press_with_a_reference_builds_the_expected_argv(self):
        """Put the key first and target with a VOM reference."""
        self.assertEqual(
            build_argv(
                "press",
                {"sessionId": "s1", "key": "Enter", "ref": "@e3"},
            ),
            ["press", "Enter", "--ref", "@e3", "--session", "s1"],
        )
        self.assertEqual(
            build_argv(
                "press",
                {"sessionId": "s1", "key": "Enter", "ref": "e3"},
            ),
            ["press", "Enter", "--ref", "e3", "--session", "s1"],
        )

    def test_press_with_a_selector_builds_the_expected_argv(self):
        """Target press with a CSS selector."""
        self.assertEqual(
            build_argv(
                "press",
                {"sessionId": "s1", "key": "Tab", "selector": "#field"},
            ),
            ["press", "Tab", "--selector", "#field", "--session", "s1"],
        )

    def test_press_without_a_target_builds_the_expected_argv(self):
        """Allow an untargeted key for the active page."""
        self.assertEqual(
            build_argv("press", {"sessionId": "s1", "key": "Escape"}),
            ["press", "Escape", "--session", "s1"],
        )

    def test_press_forwards_popup_tracking_and_observation(self):
        """Forward the popup flag and observation in bsk order."""
        self.assertEqual(
            build_argv(
                "press",
                {
                    "sessionId": "s1",
                    "key": "Escape",
                    "noPopupTracking": True,
                    "observation": "obs-1",
                },
            ),
            [
                "press",
                "Escape",
                "--session",
                "s1",
                "--no-popup-tracking",
                "--observation",
                "obs-1",
            ],
        )

    def test_press_omits_false_popup_tracking(self):
        """Leave the popup flag out when it is false or absent."""
        self.assertEqual(
            build_argv(
                "press",
                {
                    "sessionId": "s1",
                    "key": "Escape",
                    "noPopupTracking": False,
                },
            ),
            ["press", "Escape", "--session", "s1"],
        )

    def test_press_forwards_action_options(self):
        """Forward context, expectation and json to press."""
        self.assertEqual(
            build_argv(
                "press",
                {
                    "sessionId": "s1",
                    "key": "Ctrl+Alt+Left",
                    "ref": "e12",
                    "contextId": "ctx-1",
                    "expect": [
                        {"target": "#x", "field": "text", "equals": "y"}
                    ],
                    "json": 1,
                },
            ),
            [
                "press",
                "Ctrl+Alt+Left",
                "--ref",
                "e12",
                "--session",
                "s1",
                "--context",
                "ctx-1",
                "--expect",
                '[{"target":"#x","field":"text","equals":"y"}]',
                "--json",
            ],
        )

    def test_press_requires_a_key_and_a_session(self):
        """Refuse press without a key, a session or a valid session."""
        for body in (
            {"sessionId": "s1"},
            {"sessionId": "s1", "key": ""},
            {"sessionId": "s1", "key": None},
            {"key": "Enter"},
            {"sessionId": "-s", "key": "Enter"},
        ):
            with self.assertRaises(BadRequestError):
                build_argv("press", body)

    def test_press_refuses_flag_shaped_key_and_options(self):
        """Refuse flag-shaped key, selector or observation."""
        for body in (
            {"sessionId": "s1", "key": "--json"},
            {"sessionId": "s1", "key": "-Escape"},
            {"sessionId": "s1", "key": "Enter", "selector": "--all"},
            {"sessionId": "s1", "key": "Enter", "observation": "-o"},
        ):
            with self.assertRaises(BadRequestError):
                build_argv("press", body)

    def test_press_refuses_nul_and_an_overlong_key(self):
        """Refuse a NUL byte or an overlong key name."""
        with self.assertRaises(BadRequestError):
            build_argv("press", {"sessionId": "s1", "key": "En\x00ter"})
        with self.assertRaises(BadRequestError):
            build_argv("press", {"sessionId": "s1", "key": "a" * 65})

    def test_press_refuses_an_invalid_ref_or_both_targets(self):
        """Refuse a malformed ref or both targets together."""
        for body in (
            {"sessionId": "s1", "key": "Enter", "ref": "#not-a-ref"},
            {"sessionId": "s1", "key": "Enter", "ref": "@e"},
            {"sessionId": "s1", "key": "Enter", "ref": "--ref"},
            {
                "sessionId": "s1",
                "key": "Enter",
                "ref": "@e1",
                "selector": "#x",
            },
        ):
            with self.assertRaises(BadRequestError):
                build_argv("press", body)

    def test_press_forwards_tab_id_after_the_session(self):
        """Pass --tab-id after --session to target one task tab."""
        argv = build_argv(
            "press",
            {"sessionId": "s1", "key": "Escape", "tabId": 7},
        )
        self.assertEqual(
            argv,
            ["press", "Escape", "--session", "s1", "--tab-id", "7"],
        )


class FillNoClearTest(unittest.TestCase):
    """Check the fill --no-clear option."""

    def test_fill_forwards_no_clear_when_truthy(self):
        """Append --no-clear before the action options."""
        self.assertEqual(
            build_argv(
                "fill",
                {
                    "sessionId": "s1",
                    "ref": "@e2",
                    "value": "abc",
                    "noClear": True,
                    "contextId": "ctx-1",
                },
            ),
            [
                "fill",
                "--session",
                "s1",
                "--ref",
                "@e2",
                "--value",
                "abc",
                "--no-clear",
                "--context",
                "ctx-1",
            ],
        )
        self.assertEqual(
            build_argv(
                "fill",
                {
                    "sessionId": "s1",
                    "selector": "#x",
                    "value": "abc",
                    "noClear": 1,
                },
            ),
            [
                "fill",
                "--session",
                "s1",
                "--selector",
                "#x",
                "--value",
                "abc",
                "--no-clear",
            ],
        )

    def test_fill_leaves_no_clear_out_when_absent_or_false(self):
        """Keep the replace behavior when noClear is absent or false."""
        expected = [
            "fill",
            "--session",
            "s1",
            "--selector",
            "#x",
            "--value",
            "abc",
        ]
        self.assertEqual(
            build_argv(
                "fill",
                {"sessionId": "s1", "selector": "#x", "value": "abc"},
            ),
            expected,
        )
        self.assertEqual(
            build_argv(
                "fill",
                {
                    "sessionId": "s1",
                    "selector": "#x",
                    "value": "abc",
                    "noClear": False,
                },
            ),
            expected,
        )


class ClientAllowlistTest(unittest.TestCase):
    """Check the client allowlist stays equal to the proxy registry."""

    def test_press_is_in_the_proxy_allowlist(self):
        """Expose press in the Python command registry."""
        self.assertIn("press", ALLOWED_COMMANDS)

    def test_client_and_proxy_allowlists_are_equal(self):
        """Keep the client list equal to the proxy registry."""
        self.assertEqual(
            sorted(client_commands()),
            sorted(ALLOWED_COMMANDS),
        )


if __name__ == "__main__":
    unittest.main()
