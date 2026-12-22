"""Allowlist tests for the mouse wheel scroll command."""

import re
import sys
import tempfile
import unittest
from pathlib import Path

from bsk_bridge.commands import ALLOWED_COMMANDS, build_argv
from bsk_bridge.validation import BadRequestError, bounded_number

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_proxy import (  # noqa: E402
    ProxyServer,
    make_tab_fake,
)

CLIENT = Path(__file__).resolve().parent.parent / "bsk-client.mjs"


def client_commands() -> list[str]:
    """Read the command names from the client allowlist."""
    text = CLIENT.read_text(encoding="utf-8")
    start = text.index("export const ALLOWED_COMMANDS = Object.freeze([")
    end = text.index("]);", start)
    block = text[start:end]
    return re.findall(r'^  "([^"]+)",$', block, re.MULTILINE)


class WheelAllowlistTest(unittest.TestCase):
    """Check the wheel builder and its validation rules."""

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
        """Omit an axis whose value is zero without refusing the call."""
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

    def test_wheel_requires_a_session(self):
        """Refuse wheel without a valid sessionId."""
        for body in (
            {"deltaY": 100},
            {"sessionId": "", "deltaY": 100},
            {"sessionId": "-s", "deltaY": 100},
            {"tabId": 9, "deltaY": 100},
        ):
            with self.subTest(body=body), self.assertRaises(BadRequestError):
                build_argv("wheel", body)

    def test_wheel_refuses_an_invalid_ref_or_both_targets(self):
        """Refuse a malformed ref or both targets together."""
        for body in (
            {"sessionId": "s1", "ref": "#not-a-ref", "deltaY": 100},
            {"sessionId": "s1", "ref": "@e", "deltaY": 100},
            {"sessionId": "s1", "ref": "e", "deltaY": 100},
            {"sessionId": "s1", "ref": "--ref", "deltaY": 100},
            {"sessionId": "s1", "ref": "@e1", "selector": "#x", "deltaY": 100},
            {"sessionId": "s1", "selector": "--all", "deltaY": 100},
        ):
            with self.subTest(body=body), self.assertRaises(BadRequestError):
                build_argv("wheel", body)

    def test_wheel_rejects_bad_deltas(self):
        """Refuse booleans, non-finite values, empties and non-numbers."""
        bad_deltas = (
            True,
            False,
            float("nan"),
            float("inf"),
            float("-inf"),
            "nan",
            "NaN",
            "inf",
            "-inf",
            "Infinity",
            "-Infinity",
            "",
            "   ",
            "abc",
            "1,5",
            "10px",
            "1_000",
        )
        for bad in bad_deltas:
            for field, other in (
                ("deltaX", "deltaY"),
                ("deltaY", "deltaX"),
            ):
                with (
                    self.subTest(field=field, bad=bad),
                    self.assertRaises(BadRequestError),
                ):
                    build_argv(
                        "wheel",
                        {"sessionId": "s1", field: bad, other: 100},
                    )

    def test_wheel_rejects_out_of_range_deltas(self):
        """Refuse a delta outside the absolute bound and accept it."""
        for bad in (
            1_000_001,
            -1_000_001,
            "1000000.01",
            "-1000000.01",
            1e7,
            "-1e7",
        ):
            with (
                self.subTest(bad=bad),
                self.assertRaises(BadRequestError),
            ):
                build_argv(
                    "wheel",
                    {"sessionId": "s1", "deltaY": bad},
                )
        for good, expected in (
            (1_000_000, "1000000"),
            (-1_000_000, "-1000000"),
        ):
            with self.subTest(good=good):
                self.assertEqual(
                    build_argv(
                        "wheel",
                        {"sessionId": "s1", "deltaY": good},
                    ),
                    ["wheel", "--session", "s1", "--delta-y", expected],
                )

    def test_wheel_requires_a_nonzero_delta(self):
        """Refuse both deltas missing or zero and name both fields."""
        for body in (
            {"sessionId": "s1"},
            {"sessionId": "s1", "deltaX": 0},
            {"sessionId": "s1", "deltaX": 0, "deltaY": 0},
            {"sessionId": "s1", "deltaX": "0.0", "deltaY": "-0"},
            {"sessionId": "s1", "deltaX": 0.0, "deltaY": "0e3"},
            {"sessionId": "s1", "deltaX": None, "deltaY": None},
        ):
            with (
                self.subTest(body=body),
                self.assertRaises(BadRequestError) as ctx,
            ):
                build_argv("wheel", body)
            message = str(ctx.exception)
            self.assertIn("deltaX", message)
            self.assertIn("deltaY", message)

    def test_wheel_rejects_bad_modifiers(self):
        """Refuse unknown and empty modifier tokens."""
        for bad in (
            "super",
            "alt,super",
            "ALT,SUPER",
            "alt,",
            ",alt",
            "alt,,shift",
            " ",
            "alt, ,shift",
            ["alt", ""],
            42,
            True,
            "-alt",
        ):
            with (
                self.subTest(bad=bad),
                self.assertRaises(BadRequestError),
            ):
                build_argv(
                    "wheel",
                    {"sessionId": "s1", "deltaY": 100, "modifiers": bad},
                )

    def test_wheel_rejects_timeouts_outside_the_bounds(self):
        """Accept only timeoutMs inside 1..60000."""
        for bad in (0, -1, 60001, "0", "60001", "abc", ""):
            with (
                self.subTest(bad=bad),
                self.assertRaises(BadRequestError),
            ):
                build_argv(
                    "wheel",
                    {
                        "sessionId": "s1",
                        "deltaY": 100,
                        "timeoutMs": bad,
                    },
                )

    def test_wheel_rejects_flag_shaped_options_and_bad_expect(self):
        """Refuse flag-shaped observations, contexts and malformed JSON."""
        for patch in (
            {"observation": "-obs"},
            {"observation": "o" * 257},
            {"contextId": "-ctx"},
            {"contextId": "c" * 257},
            {"expect": "{not json"},
        ):
            with (
                self.subTest(patch=patch),
                self.assertRaises(BadRequestError),
            ):
                build_argv(
                    "wheel",
                    {"sessionId": "s1", "deltaY": 100, **patch},
                )


class BoundedNumberTest(unittest.TestCase):
    """Check the shared finite-number validator."""

    def test_bounded_number_accepts_numbers_and_numeric_strings(self):
        """Parse ints, floats and numeric strings within the bounds."""
        cases = (
            (5, 5.0),
            (2.5, 2.5),
            (" 1.50 ", 1.5),
            ("-2", -2.0),
            (".5", 0.5),
            ("1e2", 100.0),
            ("0", 0.0),
        )
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(
                    bounded_number({"n": raw}, "n", -1000.0, 1000.0),
                    expected,
                )

    def test_bounded_number_rejects_bad_values(self):
        """Refuse booleans, empties, non-numbers and non-finite values."""
        for raw in (
            True,
            False,
            "",
            "   ",
            "abc",
            "1,5",
            "nan",
            "inf",
            "Infinity",
            "1_000",
            float("nan"),
            float("inf"),
            float("-inf"),
            None,
            [],
            {},
        ):
            with (
                self.subTest(raw=raw),
                self.assertRaises(BadRequestError) as ctx,
            ):
                bounded_number({"n": raw}, "n", -10.0, 10.0)
            self.assertIn("n", str(ctx.exception))
        with self.assertRaises(BadRequestError):
            bounded_number({}, "n", -10.0, 10.0)

    def test_bounded_number_checks_bounds_inclusively(self):
        """Accept the bounds themselves and refuse values past them."""
        self.assertEqual(
            bounded_number({"n": 10}, "n", -10.0, 10.0),
            10.0,
        )
        self.assertEqual(
            bounded_number({"n": -10}, "n", -10.0, 10.0),
            -10.0,
        )
        for raw in (10.0001, -10.0001, "10.1", "-10.1"):
            with (
                self.subTest(raw=raw),
                self.assertRaises(BadRequestError) as ctx,
            ):
                bounded_number({"n": raw}, "n", -10.0, 10.0)
            self.assertIn("n", str(ctx.exception))


class WheelClientAllowlistTest(unittest.TestCase):
    """Check the client allowlist stays equal to the proxy registry."""

    def test_wheel_is_in_the_proxy_allowlist(self):
        """Expose wheel in the Python command registry."""
        self.assertIn("wheel", ALLOWED_COMMANDS)

    def test_wheel_is_in_the_client_allowlist(self):
        """Expose wheel in the calling-side allowlist."""
        self.assertIn("wheel", client_commands())

    def test_client_and_proxy_allowlists_are_equal(self):
        """Keep the client list equal to the proxy registry."""
        self.assertEqual(
            sorted(client_commands()),
            sorted(ALLOWED_COMMANDS),
        )


class WheelTabPreflightTest(unittest.TestCase):
    """Check the ownership preflight before a targeted wheel runs."""

    def test_wheel_with_a_tab_id_runs_the_ownership_preflight(self):
        """Run the ownership check first, then the wheel command."""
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
                {
                    "command": "wheel",
                    "sessionId": "s1",
                    "tabId": 9,
                    "selector": "#grid",
                    "deltaY": 600,
                }
            )
            self.assertEqual(code, 200)
            self.assertTrue(body["ok"])
            self.assertIn("main ok", body["stdout"])
        self.assertEqual(
            calls.read_text().splitlines(),
            [
                "tab list --session s1 --scope agent --json",
                "wheel --session s1 --tab-id 9 --selector #grid --delta-y 600",
            ],
        )
        self.assertTrue(marker.exists())

    def test_a_user_tab_wheel_is_refused_and_never_runs(self):
        """Return 403 tab_not_owned for a user tab."""
        work = Path(tempfile.mkdtemp())
        calls = work / "calls.log"
        marker = work / "ran"
        fake = make_tab_fake(
            calls,
            marker,
            '{"tabs":[{"tab_id":9,"scope":"user"}]}',
        )
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=fake,
        ) as srv:
            code, body = srv.post_json(
                {
                    "command": "wheel",
                    "sessionId": "s1",
                    "tabId": 9,
                    "selector": "#grid",
                    "deltaY": 600,
                }
            )
            self.assertEqual(code, 403)
            self.assertFalse(body["ok"])
            self.assertEqual(body["errorCode"], "tab_not_owned")
        self.assertEqual(
            calls.read_text().splitlines(),
            ["tab list --session s1 --scope agent --json"],
        )
        self.assertFalse(marker.exists(), "the wheel command ran")


if __name__ == "__main__":
    unittest.main()
