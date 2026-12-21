"""Pin the shipped example against the settings the proxy reads."""

import unittest
from pathlib import Path

from bsk_bridge.config import SETTING_KEYS

REPO = Path(__file__).resolve().parent.parent
EXAMPLE = REPO / ".env.example"


def documented_keys() -> list[str]:
    """Return the setting names listed in .env.example."""
    keys = []
    for line in EXAMPLE.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key = line.split("=", 1)[0]
        keys.append(key)
    return keys


class EnvExampleTest(unittest.TestCase):
    """Check the example against the settings the proxy reads."""

    # Safe defaults may appear as values; deployment values must not.
    SAFE_VALUES = {
        "BSK_PROXY_BIND": "127.0.0.1",
        "BSK_PROXY_PORT": "5280",
    }

    def test_it_exists_and_carries_no_deployment_value(self) -> None:
        """Refuse any deployment value in the example file."""
        self.assertTrue(EXAMPLE.exists())
        for line in EXAMPLE.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, _, value = line.partition("=")
            if key in self.SAFE_VALUES:
                self.assertEqual(
                    value,
                    self.SAFE_VALUES[key],
                    f"{key} drifted from its safe default",
                )
                continue
            self.assertEqual(
                value,
                "",
                f"{key} carries a value in .env.example",
            )

    def test_every_setting_the_proxy_reads_is_documented(self) -> None:
        """Document every setting the proxy reads."""
        read = set(SETTING_KEYS)
        documented = set(documented_keys())
        self.assertEqual(
            read - documented,
            set(),
            "the proxy reads settings the example omits",
        )

    def test_the_required_settings_are_marked_required(self) -> None:
        """Mark the token and the bsk path as required."""
        text = EXAMPLE.read_text()
        for key in ("BSK_PROXY_TOKEN=", "BSK_PROXY_BSK="):
            at = text.index(key)
            block_start = text.rfind("\n\n", 0, at)
            self.assertIn(
                "Required.",
                text[block_start:at],
                f"{key} is not marked as required",
            )

    def test_the_example_is_not_gitignored(self) -> None:
        """Keep the example tracked and the real .env ignored."""
        ignored = (REPO / ".gitignore").read_text().splitlines()
        self.assertNotIn(".env.example", ignored)
        self.assertIn(".env", ignored)


if __name__ == "__main__":
    unittest.main()
