"""Validation tests for the wheel builder and numbers."""

import unittest

from bsk_bridge.commands import build_argv
from bsk_bridge.validation import BadRequestError, bounded_number


class WheelValidationTest(unittest.TestCase):
    """Check the wheel argument validation rules."""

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
        """Refuse booleans, non-finite values, empties and text."""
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
        """Refuse flag-shaped options and malformed JSON."""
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
        """Refuse booleans, empties and non-finite values."""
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


if __name__ == "__main__":
    unittest.main()
