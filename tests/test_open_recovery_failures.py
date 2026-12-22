"""Tests for open recovery fail-closed and non-marker paths."""

import tempfile
import unittest
from pathlib import Path

from tests.test_open_recovery import (
    MARKER,
    OLD,
    TOKEN,
    make_recovery_fake,
    open_failure,
    session_table,
)
from tests.test_proxy import ProxyServer


class OpenRecoveryFailuresTest(unittest.TestCase):
    """Check the fail-closed and non-marker open recovery paths."""

    def test_ambiguous_or_mismatched_candidates_fail_closed(self):
        """Return the original failure without sync on ambiguity."""
        open_line = "open https://example.com --browser b1 --json"
        cases = (
            (
                "two new sessions",
                session_table(
                    OLD,
                    {"session_id": "new1", "browser_instance_id": "b1"},
                    {"session_id": "new2", "browser_instance_id": "b1"},
                ),
            ),
            (
                "browser mismatch",
                session_table(
                    OLD,
                    {"session_id": "new1", "browser_instance_id": "b2"},
                ),
            ),
            (
                "candidate without a browser id",
                session_table(OLD, {"session_id": "new1"}),
            ),
            ("no new session", session_table(OLD)),
        )
        for name, after in cases:
            work = Path(tempfile.mkdtemp())
            calls = work / "calls.log"
            fake = make_recovery_fake(
                work,
                session_table(OLD),
                after,
                open_stdout=open_failure(),
            )
            with (
                self.subTest(name=name),
                ProxyServer(
                    {"BSK_PROXY_TOKEN": TOKEN},
                    fake_bsk=fake,
                ) as srv,
            ):
                code, body = srv.post_json(
                    {
                        "command": "open",
                        "url": "https://example.com",
                        "browser": "b1",
                        "json": 1,
                    }
                )
            self.assertEqual(code, 200)
            self.assertFalse(body["ok"])
            self.assertEqual(body["errorCode"], "bsk_failed")
            self.assertEqual(body["details"], MARKER)
            self.assertEqual(body["bskError"]["data"], MARKER)
            self.assertNotIn("sessionId", body)
            self.assertNotIn("recovered", body)
            self.assertNotIn("warning", body)
            self.assertNotIn("sessionCreated", body)
            self.assertEqual(
                calls.read_text().splitlines(),
                [
                    "session list --json",
                    open_line,
                    "session list --json",
                ],
            )

    def test_unusable_session_listings_skip_recovery(self):
        """Keep the original failure when a listing is unusable."""
        open_line = "open https://example.com --browser b1 --json"
        new = session_table(
            OLD,
            {"session_id": "new1", "browser_instance_id": "b1"},
        )
        cases = (
            (
                "malformed snapshot",
                "not json",
                new,
                0,
                ["session list --json", open_line],
            ),
            (
                "failed second listing",
                session_table(OLD),
                "daemon failed",
                1,
                ["session list --json", open_line, "session list --json"],
            ),
            (
                "malformed second listing",
                session_table(OLD),
                "not json",
                0,
                ["session list --json", open_line, "session list --json"],
            ),
        )
        for name, before, after, after_exit, expected in cases:
            work = Path(tempfile.mkdtemp())
            calls = work / "calls.log"
            fake = make_recovery_fake(
                work,
                before,
                after,
                open_stdout=open_failure(),
                after_exit=after_exit,
            )
            with (
                self.subTest(name=name),
                ProxyServer(
                    {"BSK_PROXY_TOKEN": TOKEN},
                    fake_bsk=fake,
                ) as srv,
            ):
                _, body = srv.post_json(
                    {
                        "command": "open",
                        "url": "https://example.com",
                        "browser": "b1",
                        "json": 1,
                    }
                )
            self.assertFalse(body["ok"])
            self.assertNotIn("sessionId", body)
            self.assertNotIn("recovered", body)
            self.assertNotIn("warning", body)
            self.assertEqual(calls.read_text().splitlines(), expected)

    def test_non_marker_failure_does_not_recover(self):
        """Never recover when the failure has no marker."""
        work = Path(tempfile.mkdtemp())
        calls = work / "calls.log"
        failure = open_failure(data="page interaction coverage is unavailable")
        fake = make_recovery_fake(
            work,
            session_table(OLD),
            session_table(
                OLD,
                {"session_id": "new1", "browser_instance_id": "b1"},
            ),
            open_stdout=failure,
        )
        with ProxyServer({"BSK_PROXY_TOKEN": TOKEN}, fake_bsk=fake) as srv:
            code, body = srv.post_json(
                {
                    "command": "open",
                    "url": "https://example.com",
                    "browser": "b1",
                    "json": 1,
                }
            )
        self.assertEqual(code, 200)
        self.assertFalse(body["ok"])
        self.assertEqual(body["errorCode"], "bsk_failed")
        self.assertEqual(
            body["details"],
            "page interaction coverage is unavailable",
        )
        self.assertEqual(body["stdout"], failure)
        self.assertNotIn("sessionId", body)
        self.assertNotIn("recovered", body)
        self.assertNotIn("warning", body)
        self.assertEqual(
            calls.read_text().splitlines(),
            [
                "session list --json",
                "open https://example.com --browser b1 --json",
            ],
        )


if __name__ == "__main__":
    unittest.main()
