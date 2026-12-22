"""Client parity and tab preflight tests for the wheel command."""

import re
import sys
import tempfile
import unittest
from pathlib import Path

from bsk_bridge.commands import ALLOWED_COMMANDS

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
