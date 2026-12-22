"""Allowlist tests for the wheel builder and argv."""

import unittest

from bsk_bridge.commands import build_argv


class WheelAllowlistTest(unittest.TestCase):
    """Check the wheel builder argv and option order."""

    def test_wheel_with_a_selector_builds_the_expected_argv(self):
        """Target the grid container with a CSS selector."""
        self.assertEqual(
            build_argv(
                "wheel",
                {
                    "sessionId": "s1",
                    "selector": '[role="grid"]',
                    "deltaY": 600,
                },
            ),
            [
                "wheel",
                "--session",
                "s1",
                "--selector",
                '[role="grid"]',
                "--delta-y",
                "600",
            ],
        )

    def test_wheel_with_a_reference_builds_the_expected_argv(self):
        """Target the grid container with a VOM reference."""
        for ref in ("@e12", "e12"):
            expected_ref = ref
            with self.subTest(ref=ref):
                self.assertEqual(
                    build_argv(
                        "wheel",
                        {
                            "sessionId": "s1",
                            "ref": ref,
                            "deltaY": -120,
                        },
                    ),
                    [
                        "wheel",
                        "--session",
                        "s1",
                        "--ref",
                        expected_ref,
                        "--delta-y",
                        "-120",
                    ],
                )

    def test_wheel_without_a_target_builds_the_expected_argv(self):
        """Allow an untargeted wheel on the page."""
        self.assertEqual(
            build_argv(
                "wheel",
                {
                    "sessionId": "s1",
                    "deltaY": -300,
                    "observation": "obs-1",
                    "contextId": "ctx-1",
                },
            ),
            [
                "wheel",
                "--session",
                "s1",
                "--delta-y",
                "-300",
                "--observation",
                "obs-1",
                "--context",
                "ctx-1",
            ],
        )

    def test_wheel_accepts_both_axes_and_preserves_text(self):
        """Pass both axes in their stripped numeric text."""
        self.assertEqual(
            build_argv(
                "wheel",
                {
                    "sessionId": "s1",
                    "deltaX": " 0012.50 ",
                    "deltaY": -40,
                },
            ),
            [
                "wheel",
                "--session",
                "s1",
                "--delta-x",
                "0012.50",
                "--delta-y",
                "-40",
            ],
        )
        self.assertEqual(
            build_argv(
                "wheel",
                {"sessionId": "s1", "deltaX": 12.5, "deltaY": "1e2"},
            ),
            [
                "wheel",
                "--session",
                "s1",
                "--delta-x",
                "12.5",
                "--delta-y",
                "1e2",
            ],
        )

    def test_wheel_omits_a_zero_axis(self):
        """Omit a zero axis without refusing the call."""
        self.assertEqual(
            build_argv(
                "wheel",
                {"sessionId": "s1", "deltaX": 0, "deltaY": 100},
            ),
            ["wheel", "--session", "s1", "--delta-y", "100"],
        )
        self.assertEqual(
            build_argv(
                "wheel",
                {"sessionId": "s1", "deltaX": -80, "deltaY": "0"},
            ),
            ["wheel", "--session", "s1", "--delta-x", "-80"],
        )

    def test_wheel_forwards_modifiers(self):
        """Lowercase and join the comma-separated modifiers."""
        self.assertEqual(
            build_argv(
                "wheel",
                {
                    "sessionId": "s1",
                    "deltaY": 160,
                    "modifiers": "Shift,ctrl",
                },
            ),
            [
                "wheel",
                "--session",
                "s1",
                "--delta-y",
                "160",
                "--modifiers",
                "shift,ctrl",
            ],
        )
        self.assertEqual(
            build_argv(
                "wheel",
                {
                    "sessionId": "s1",
                    "deltaY": 160,
                    "modifiers": ["Alt", "Meta"],
                },
            ),
            [
                "wheel",
                "--session",
                "s1",
                "--delta-y",
                "160",
                "--modifiers",
                "alt,meta",
            ],
        )
        for modifiers in (None, ""):
            with self.subTest(modifiers=modifiers):
                argv = build_argv(
                    "wheel",
                    {
                        "sessionId": "s1",
                        "deltaY": 160,
                        "modifiers": modifiers,
                    },
                )
                self.assertNotIn("--modifiers", argv)

    def test_wheel_forwards_timeout(self):
        """Send the timeout in milliseconds."""
        self.assertEqual(
            build_argv(
                "wheel",
                {"sessionId": "s1", "deltaY": 100, "timeoutMs": 1500},
            ),
            [
                "wheel",
                "--session",
                "s1",
                "--delta-y",
                "100",
                "--timeout",
                "1500ms",
            ],
        )
        for timeout in (1, 60000, "250"):
            with self.subTest(timeout=timeout):
                argv = build_argv(
                    "wheel",
                    {
                        "sessionId": "s1",
                        "deltaY": 100,
                        "timeoutMs": timeout,
                    },
                )
                self.assertEqual(
                    argv[-2:],
                    ["--timeout", f"{timeout}ms"],
                )

    def test_wheel_forwards_observation_context_expect_and_json(self):
        """Forward the action options and the JSON envelope."""
        self.assertEqual(
            build_argv(
                "wheel",
                {
                    "sessionId": "s1",
                    "deltaY": 100,
                    "observation": "obs-1",
                    "contextId": "ctx-1",
                    "expect": [
                        {"target": "#x", "field": "text", "equals": "y"}
                    ],
                    "json": 1,
                },
            ),
            [
                "wheel",
                "--session",
                "s1",
                "--delta-y",
                "100",
                "--observation",
                "obs-1",
                "--context",
                "ctx-1",
                "--expect",
                '[{"target":"#x","field":"text","equals":"y"}]',
                "--json",
            ],
        )

    def test_wheel_keeps_the_exact_option_order(self):
        """Emit every option in the documented order."""
        self.assertEqual(
            build_argv(
                "wheel",
                {
                    "sessionId": "s1",
                    "tabId": 9,
                    "selector": "#grid",
                    "deltaX": 12.5,
                    "deltaY": "-120.50",
                    "modifiers": "Shift,ctrl",
                    "timeoutMs": 1500,
                    "observation": "obs-1",
                    "contextId": "ctx-1",
                    "expect": {
                        "target": "#grid",
                        "field": "text",
                        "equals": "x",
                    },
                    "json": True,
                },
            ),
            [
                "wheel",
                "--session",
                "s1",
                "--tab-id",
                "9",
                "--selector",
                "#grid",
                "--delta-x",
                "12.5",
                "--delta-y",
                "-120.50",
                "--modifiers",
                "shift,ctrl",
                "--timeout",
                "1500ms",
                "--observation",
                "obs-1",
                "--context",
                "ctx-1",
                "--expect",
                '{"target":"#grid","field":"text","equals":"x"}',
                "--json",
            ],
        )

    def test_wheel_forwards_tab_id_after_the_session(self):
        """Pass --tab-id after --session before the target."""
        expected = [
            "wheel",
            "--session",
            "s1",
            "--tab-id",
            "7",
            "--selector",
            "#grid",
            "--delta-y",
            "500",
        ]
        for tab in (7, "7"):
            with self.subTest(tab=tab):
                self.assertEqual(
                    build_argv(
                        "wheel",
                        {
                            "sessionId": "s1",
                            "tabId": tab,
                            "selector": "#grid",
                            "deltaY": 500,
                        },
                    ),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
