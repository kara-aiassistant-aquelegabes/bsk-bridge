"""Prove the leak guard catches each kind of value it claims to catch.

A guard that has never fired is a guard nobody has tested. Each case
writes a probe file containing one value and asserts the guard flags it,
then removes the file.
"""

import unittest

from tests.test_docs import ALLOWED, LEAKS

PROBES = [
    # Addresses here are RFC 5737 documentation ranges and RFC 1918
    # private ranges: they prove the pattern with no deployment address.
    ("private address", "the bridge listens on 203.0.113.10:5280"),
    ("private address", "reach it at 198.51.100.7"),
    ("private address", "127.0.0.1 is fine but 10.0.0.5 is not"),
    (
        "windows path",
        "the binary is /mnt/c/Users/example/.local/bin/bsk.exe",
    ),
    ("bearer token", "BSK_PROXY_TOKEN=bsk_exampleTokenValue12345678"),
    ("home directory of a user", "stored in /home/alice/bsk-proxy/.env"),
    ("windows user profile", r"C:\Users\example\.bsk"),
]


class LeakGuardTest(unittest.TestCase):
    """Check the leak patterns against positive and negative probes."""

    def test_each_probe_is_flagged_by_the_matching_rule(self):
        """Flag every probe with the rule it names."""
        for label, text in PROBES:
            with self.subTest(probe=text):
                hits = [
                    name
                    for name, pattern in LEAKS.items()
                    if pattern.search(text)
                ]
                self.assertIn(
                    label,
                    hits,
                    f"the guard missed {label}: {text}",
                )

    def test_documented_placeholders_are_not_flagged(self):
        """Do not flag documented loopback and wildcard placeholders."""
        for text in (
            "set BSK_PROXY_BIND=127.0.0.1",
            "bind 0.0.0.0 only when you understand it",
            "chrome 158.0.0.0",
            "127.0.0.1:5280",
        ):
            with self.subTest(placeholder=text):
                hits = [
                    name
                    for name, pattern in LEAKS.items()
                    if pattern.search(text)
                ]
                self.assertEqual(
                    hits,
                    [],
                    f"a placeholder was flagged: {text} -> {hits}",
                )

    def test_the_allowed_list_covers_the_documented_addresses(self):
        """Keep the documented placeholder addresses allowed."""
        self.assertIn("127.0.0.1", ALLOWED)
        self.assertIn("0.0.0.0", ALLOWED)


if __name__ == "__main__":
    unittest.main()
