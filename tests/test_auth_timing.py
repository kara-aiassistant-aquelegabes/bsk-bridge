"""Pin the constant-time token comparison.

A timing test on a real socket is too noisy to be a reliable gate, so this test
pins the decision at the source: the comparison must go through
`secrets.compare_digest` and must not be a plain equality. It fails the moment
someone replaces it with `==`, which is exactly the regression that a suite
measuring only accept/reject would never notice.
"""

import importlib.util
import inspect
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def load_module():
    spec = importlib.util.spec_from_file_location("bsk_pyproxy_timing", REPO / "bsk-pyproxy.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["bsk_pyproxy_timing"] = module
    spec.loader.exec_module(module)
    return module


class ConstantTimeCompareTest(unittest.TestCase):
    def setUp(self):
        self.proxy = load_module()
        self.source = inspect.getsource(self.proxy.Handler._authorized)

    def test_the_comparison_uses_compare_digest(self):
        self.assertIn("secrets.compare_digest", self.source)

    def test_the_comparison_is_not_plain_equality(self):
        self.assertNotRegex(self.source, r"header\[7:\]\s*==")

    def test_the_comparison_receives_both_sides_in_full(self):
        # compare_digest returning early on a shorter string would reinstate the
        # timing leak, so the token must not be truncated or sliced away.
        self.assertRegex(self.source, r"compare_digest\(\s*header\[7:\]\s*,\s*TOKEN\s*\)")


if __name__ == "__main__":
    unittest.main()
