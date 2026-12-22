"""Tests for open recovery after the observation identity failure."""

import json
import tempfile
import unittest
from pathlib import Path

from tests.test_proxy import ProxyServer, make_fake

TOKEN = "t" * 24
MARKER = (
    "observation document identity changed or could not be verified; "
    "observe again"
)
OLD = {"session_id": "old", "browser_instance_id": "b1"}


def session_table(*entries):
    """Encode session entries as the JSON session list bsk prints."""
    return json.dumps(list(entries), separators=(",", ":"))


def open_failure(data=MARKER):
    """Encode the structured open error bsk prints for the marker."""
    return json.dumps(
        {
            "code": "bsk_failed",
            "message": "browser rejected the underlying CDP call",
            "hint": "confirm the tab is still loaded",
            "exit_code": 1,
            "data": data,
        },
        separators=(",", ":"),
    )


def make_recovery_fake(
    work,
    before,
    after,
    *,
    open_exit=1,
    open_stdout="",
    open_stderr="",
    open_sleep=0,
    after_exit=0,
    sync_exit=0,
    sync_stdout="",
    sync_stderr="",
    sync_sleep=0,
):
    """Build a fake bsk that scripts session lists, open and sync."""
    calls = work / "calls.log"
    state = work / "list-state"
    script = [
        "#!/bin/sh",
        f'printf "%s\\n" "$*" >> "{calls}"',
        'if [ "$1" = "session" ] && [ "$2" = "list" ]; then',
        f'  count=$(cat "{state}" 2>/dev/null || echo 0)',
        '  if [ "$count" = "0" ]; then',
        f"    printf '%s\\n' '{before}'",
        f'    echo 1 > "{state}"',
        "    exit 0",
        "  fi",
    ]
    if after_exit:
        if after:
            script.append(f"  printf '%s\\n' '{after}' >&2")
        script.append(f"  exit {after_exit}")
    else:
        script.append(f"  printf '%s\\n' '{after}'")
        script.append("  exit 0")
    script.append("fi")
    script.append(
        'if [ "$1" = "open" ] || '
        '{ [ "$1" = "--scope" ] && [ "$3" = "open" ]; }; then'
    )
    if open_sleep:
        script.append(f"  sleep {open_sleep}")
    if open_stdout:
        script.append(f"  printf '%s\\n' '{open_stdout}'")
    if open_stderr:
        script.append(f"  printf '%s\\n' '{open_stderr}' >&2")
    script.append(f"  exit {open_exit}")
    script.append("fi")
    script.append('if [ "$1" = "cooperate" ] && [ "$2" = "sync" ]; then')
    if sync_sleep:
        script.append(f"  sleep {sync_sleep}")
    if sync_stdout:
        script.append(f"  printf '%s\\n' '{sync_stdout}'")
    if sync_stderr:
        script.append(f"  printf '%s\\n' '{sync_stderr}' >&2")
    script.append(f"  exit {sync_exit}")
    script.append("fi")
    script.append('printf "%s\\n" "unexpected: $*" >&2')
    script.append("exit 99")
    return make_fake("\n".join(script) + "\n")


class OpenRecoveryTest(unittest.TestCase):
    """Check bounded open recovery after a created-session failure."""

    def test_recovered_open_returns_the_sync_reply_with_session_fields(self):
        """Detect the new session and recover it with one sync."""
        work = Path(tempfile.mkdtemp())
        calls = work / "calls.log"
        log_file = work / "audit.log"
        fake = make_recovery_fake(
            work,
            session_table(OLD),
            session_table(
                OLD,
                {"session_id": "new1", "browser_instance_id": "b1"},
            ),
            open_stdout=open_failure(),
            open_sleep=0.1,
            sync_stdout='{"context_id":"c1"}',
            sync_stderr="sync note",
            sync_sleep=0.1,
        )
        env = {
            "BSK_PROXY_TOKEN": TOKEN,
            "BSK_LOG_FILE": str(log_file),
        }
        with ProxyServer(env, fake_bsk=fake) as srv:
            code, body = srv.post_json(
                {
                    "command": "open",
                    "url": "https://example.com",
                    "scope": "s1",
                    "browser": "b1",
                    "json": 1,
                    "compact": 1,
                }
            )
        self.assertEqual(code, 200)
        self.assertTrue(body["ok"])
        self.assertEqual(body["sessionId"], "new1")
        self.assertIs(body["recovered"], True)
        self.assertIn("recovered", body["warning"])
        self.assertEqual(body["stdout"], '{"context_id":"c1"}')
        self.assertEqual(body["stderr"], "sync note")
        self.assertIsInstance(body["durationMs"], int)
        self.assertGreaterEqual(body["durationMs"], 170)
        self.assertNotIn("bskError", body)
        self.assertTrue(body["requestId"])
        self.assertEqual(
            calls.read_text().splitlines(),
            [
                "session list --json",
                "--scope s1 open https://example.com --browser b1 "
                "--json --compact",
                "session list --json",
                "cooperate sync --json --session new1 --compact",
            ],
        )
        entry = json.loads(
            log_file.read_text().strip().splitlines()[-1].split(" ", 1)[1]
        )
        self.assertEqual(entry["command"], "open")
        self.assertTrue(entry["ok"])
        self.assertEqual(entry["ms"], body["durationMs"])
        self.assertNotIn("targetId", entry)
        self.assertNotIn("example.com", log_file.read_text())

    def test_failed_recovery_enriches_the_original_open_failure(self):
        """Enrich the original failure when the recovery sync fails."""
        work = Path(tempfile.mkdtemp())
        calls = work / "calls.log"
        failure = open_failure()
        fake = make_recovery_fake(
            work,
            session_table(OLD),
            session_table(
                OLD,
                {"session_id": "new1", "browser_instance_id": "b1"},
            ),
            open_stdout=failure,
            sync_stderr="sync failed",
            sync_exit=1,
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
        self.assertEqual(body["sessionId"], "new1")
        self.assertIs(body["recovered"], False)
        self.assertIs(body["sessionCreated"], True)
        self.assertIn("recovery sync failed", body["warning"])
        self.assertEqual(body["errorCode"], "bsk_failed")
        self.assertEqual(
            body["message"],
            "browser rejected the underlying CDP call",
        )
        self.assertEqual(body["details"], MARKER)
        self.assertEqual(body["bskError"]["data"], MARKER)
        self.assertEqual(body["stdout"], failure)
        self.assertTrue(body["requestId"])
        self.assertEqual(
            calls.read_text().splitlines(),
            [
                "session list --json",
                "open https://example.com --browser b1 --json",
                "session list --json",
                "cooperate sync --json --session new1",
            ],
        )

    def test_explicit_session_id_recovers_without_a_session_lookup(self):
        """Use the explicit sessionId without listing sessions."""
        work = Path(tempfile.mkdtemp())
        calls = work / "calls.log"
        fake = make_recovery_fake(
            work,
            "[]",
            "[]",
            open_stderr=f"browser rejected: {MARKER}",
            sync_stdout='{"context_id":"c2"}',
        )
        with ProxyServer({"BSK_PROXY_TOKEN": TOKEN}, fake_bsk=fake) as srv:
            code, body = srv.post_json(
                {
                    "command": "open",
                    "url": "https://example.com",
                    "sessionId": "s1",
                    "browser": "b1",
                }
            )
        self.assertEqual(code, 200)
        self.assertTrue(body["ok"])
        self.assertEqual(body["sessionId"], "s1")
        self.assertIs(body["recovered"], True)
        self.assertIn("recovered", body["warning"])
        self.assertNotIn("sessionCreated", body)
        self.assertEqual(body["stdout"], '{"context_id":"c2"}')
        self.assertEqual(
            calls.read_text().splitlines(),
            [
                "open https://example.com --browser b1 --session s1",
                "cooperate sync --session s1",
            ],
        )

    def test_explicit_session_id_failure_has_no_session_created_flag(self):
        """Mark only a detected new session as created."""
        work = Path(tempfile.mkdtemp())
        calls = work / "calls.log"
        fake = make_recovery_fake(
            work,
            "[]",
            "[]",
            open_stdout=open_failure(),
            sync_stderr="sync failed",
            sync_exit=1,
        )
        with ProxyServer({"BSK_PROXY_TOKEN": TOKEN}, fake_bsk=fake) as srv:
            _, body = srv.post_json(
                {
                    "command": "open",
                    "url": "https://example.com",
                    "sessionId": "s1",
                }
            )
        self.assertFalse(body["ok"])
        self.assertEqual(body["sessionId"], "s1")
        self.assertIs(body["recovered"], False)
        self.assertNotIn("sessionCreated", body)
        self.assertEqual(body["bskError"]["code"], "bsk_failed")
        self.assertEqual(
            calls.read_text().splitlines(),
            [
                "open https://example.com --session s1",
                "cooperate sync --session s1",
            ],
        )

    def test_ambiguous_or_mismatched_candidates_fail_closed(self):
        """Return the original failure without sync when no unique match."""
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
        """Keep the original failure when a listing cannot be trusted."""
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
        """Never recover when the failure lacks the observation marker."""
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

    def test_successful_open_is_returned_unchanged(self):
        """Return an ok open reply without recovery."""
        work = Path(tempfile.mkdtemp())
        calls = work / "calls.log"
        fake = make_recovery_fake(
            work,
            session_table(OLD),
            session_table(OLD),
            open_exit=0,
            open_stdout='{"session_id":"s1"}',
        )
        with ProxyServer({"BSK_PROXY_TOKEN": TOKEN}, fake_bsk=fake) as srv:
            _, body = srv.post_json(
                {
                    "command": "open",
                    "url": "https://example.com",
                    "browser": "b1",
                }
            )
        self.assertTrue(body["ok"])
        self.assertEqual(body["stdout"], '{"session_id":"s1"}')
        self.assertNotIn("recovered", body)
        self.assertNotIn("sessionId", body)
        self.assertNotIn("warning", body)
        self.assertEqual(
            calls.read_text().splitlines(),
            [
                "session list --json",
                "open https://example.com --browser b1",
            ],
        )


if __name__ == "__main__":
    unittest.main()
