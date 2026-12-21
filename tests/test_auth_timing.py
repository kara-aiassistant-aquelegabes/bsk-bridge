"""Pin the constant-time token comparison.

A timing test on a real socket is too noisy to be a reliable gate, so
this test pins the decision at the source: the comparison must go
through ``secrets.compare_digest`` and must not be plain equality.
"""

import inspect
import unittest

from bsk_bridge import server


class ConstantTimeCompareTest(unittest.TestCase):
    """Check the authorization comparison at the source level."""

    def setUp(self) -> None:  # noqa: N802
        """Capture the source of the authorization helper."""
        self.source = inspect.getsource(server.ProxyHandler._authorized)

    def test_the_comparison_uses_compare_digest(self):
        """Use secrets.compare_digest for the token check."""
        self.assertIn("secrets.compare_digest", self.source)

    def test_the_comparison_is_not_plain_equality(self):
        """Do not compare the token with plain equality."""
        self.assertNotRegex(self.source, r"header\[7:\]\s*==")

    def test_the_comparison_receives_both_sides_in_full(self):
        """Pass the full header token and the full stored token."""
        self.assertRegex(
            self.source,
            r"compare_digest\(\s*header\[7:\]\s*,\s*token\s*\)",
        )


if __name__ == "__main__":
    unittest.main()
