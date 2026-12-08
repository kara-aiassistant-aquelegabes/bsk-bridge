"""Pin the shipped example: every setting the proxy reads appears, with no value."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXAMPLE = REPO / ".env.example"
PROXY = REPO / "bsk-pyproxy.py"


def documented_keys():
    keys = []
    for line in EXAMPLE.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key = line.split("=", 1)[0]
        keys.append(key)
    return keys


class EnvExampleTest(unittest.TestCase):
    # Safe defaults may appear as values; anything deployment-specific must not.
    SAFE_VALUES = {"BSK_PROXY_BIND": "127.0.0.1", "BSK_PROXY_PORT": "5280"}

    def test_it_exists_and_carries_no_deployment_value(self):
        self.assertTrue(EXAMPLE.exists())
        for line in EXAMPLE.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, _, value = line.partition("=")
            if key in self.SAFE_VALUES:
                self.assertEqual(value, self.SAFE_VALUES[key], f"{key} drifted from its safe default")
                continue
            self.assertEqual(value, "", f"{key} carries a value in .env.example")

    def test_every_setting_the_proxy_reads_is_documented(self):
        read = set(re.findall(r'cfg\("([A-Z_]+)"', PROXY.read_text()))
        documented = set(documented_keys())
        self.assertEqual(read - documented, set(), "the proxy reads settings the example omits")

    def test_the_required_settings_are_marked_required(self):
        text = EXAMPLE.read_text()
        for key in ("BSK_PROXY_TOKEN=", "BSK_PROXY_BSK="):
            at = text.index(key)
            block_start = text.rfind("\n\n", 0, at)
            self.assertIn("Required.", text[block_start:at], f"{key} is not marked as required")

    def test_the_example_is_not_gitignored(self):
        ignored = (REPO / ".gitignore").read_text().splitlines()
        self.assertNotIn(".env.example", ignored)
        self.assertIn(".env", ignored)


if __name__ == "__main__":
    unittest.main()
