"""Tests for how the proxy reports a bsk failure, with a fake binary."""

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_proxy import ProxyServer  # noqa: E402


def make_fake(script: str) -> Path:
    """Write an executable shell script and return its path."""
    fd, name = tempfile.mkstemp(prefix="fake-bsk-", suffix=".sh")
    os.write(fd, script.encode())
    os.close(fd)
    path = Path(name)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


class DaemonDiagnosisTest(unittest.TestCase):
    """Check hint, success and startup error handling."""

    def test_breakaway_error_carries_a_hint(self):
        """Return the daemon hint for the Windows breakaway error."""
        fake = make_fake(
            "#!/bin/sh\n"
            "echo 'cannot start an independent Windows daemon; "
            "os error 5' >&2\n"
            "exit 2\n"
        )
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=fake,
        ) as srv:
            code, body = srv.post_json({"command": "status"})
            self.assertEqual(code, 200)
            self.assertFalse(body["ok"])
            self.assertIn("start it on the host", body["hint"].lower())

    def test_a_plain_failure_carries_no_hint(self):
        """Leave hint out for a plain browser failure."""
        fake = make_fake(
            "#!/bin/sh\necho 'no online browser matches' >&2\nexit 1\n"
        )
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=fake,
        ) as srv:
            _, body = srv.post_json({"command": "status"})
            self.assertFalse(body["ok"])
            self.assertNotIn("hint", body)
            self.assertEqual(body["code"], 1)

    def test_success_passes_stdout_through(self):
        """Pass stdout through on a successful call."""
        fake = make_fake("#!/bin/sh\necho 'daemon version 1.0'\n")
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=fake,
        ) as srv:
            _, body = srv.post_json({"command": "status"})
            self.assertTrue(body["ok"])
            self.assertIn("daemon version", body["stdout"])

    def test_the_child_never_gets_auto_start(self):
        """Export BSK_AUTO_START=0 to every child."""
        # The fake prints its environment, so the test proves the proxy
        # exports BSK_AUTO_START=0 rather than trusting the source.
        fake = make_fake('#!/bin/sh\necho "auto=${BSK_AUTO_START:-unset}"\n')
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=fake,
        ) as srv:
            _, body = srv.post_json({"command": "status"})
            self.assertIn("auto=0", body["stdout"])

    def test_a_missing_binary_is_reported_not_raised(self):
        """Report a missing bsk binary without raising."""
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=Path("/nonexistent/bsk-binary"),
        ) as srv:
            _, body = srv.post_json({"command": "status"})
            self.assertFalse(body["ok"])
            self.assertIn("not found", body["error"])

    def test_unknown_command_returns_400_and_never_runs_the_binary(self):
        """Refuse an unknown command before starting the binary."""
        marker = Path(tempfile.mkdtemp()) / "invoked"
        fake = make_fake(f"#!/bin/sh\ntouch {marker}\n")
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=fake,
        ) as srv:
            code, body = srv.post_json({"command": "rm -rf /"})
            self.assertEqual(code, 400)
            self.assertIn("unknown command", body["error"])
            self.assertFalse(
                marker.exists(),
                "the fake binary ran for a refused command",
            )


class StructuredReplyTest(unittest.TestCase):
    """Check structured errors, audit fields and output caps."""

    def test_a_bsk_json_error_is_passed_through_with_its_fields(self):
        """Forward every structured error field from bsk."""
        fake = make_fake(
            "#!/bin/sh\n"
            'printf \'%s\\n\' \'{"code":"dialog_pending",'
            '"message":"needs decision","hint":"decide the dialog",'
            '"exit_code":6,"data":{"effect_state":"unknown",'
            '"dispatched":false,"operation_id":"op-1"}}\'\n'
            "exit 6\n"
        )
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=fake,
        ) as srv:
            code, body = srv.post_json({"command": "sync", "sessionId": "s1"})
            self.assertEqual(code, 200)
            self.assertFalse(body["ok"])
            self.assertEqual(body["errorCode"], "dialog_pending")
            self.assertEqual(body["message"], "needs decision")
            self.assertEqual(body["hint"], "decide the dialog")
            self.assertEqual(body["details"]["operation_id"], "op-1")
            self.assertEqual(body["effectState"], "unknown")
            self.assertIs(body["dispatched"], False)
            self.assertEqual(body["bskError"]["exit_code"], 6)
            self.assertTrue(body["requestId"])
            self.assertIn("dialog_pending", body["stdout"])

    def test_request_id_and_target_are_audited_without_payload(self):
        """Audit the request id and dialog target, never the payload."""
        log_dir = Path(tempfile.mkdtemp())
        log_file = log_dir / "audit.log"
        fake = make_fake(
            "#!/bin/sh\n"
            "printf '%s\\n' "
            '\'{"session_id":"s1","dialog":{"id":"d1"}}\'\n'
            "exit 0\n"
        )
        env = {
            "BSK_PROXY_TOKEN": "t" * 24,
            "BSK_LOG_FILE": str(log_file),
        }
        with ProxyServer(env, fake_bsk=fake) as srv:
            _, body = srv.post_json(
                {
                    "command": "dialog accept",
                    "sessionId": "s1",
                    "dialogId": "d1",
                    "text": "private prompt text",
                }
            )
            self.assertTrue(body["ok"])
            self.assertTrue(body["requestId"])
        entry = json.loads(
            log_file.read_text().strip().splitlines()[-1].split(" ", 1)[1]
        )
        self.assertEqual(entry["requestId"], body["requestId"])
        self.assertEqual(entry["command"], "dialog accept")
        self.assertEqual(entry["targetId"], "d1")
        self.assertTrue(entry["ok"])
        self.assertNotIn("private prompt text", log_file.read_text())
        self.assertNotIn('"dialog"', log_file.read_text())

    def test_proxy_level_errors_carry_a_code_and_request_id(self):
        """Carry errorCode and requestId on proxy-level errors."""
        with ProxyServer({"BSK_PROXY_TOKEN": "t" * 24}) as srv:
            code, body = srv.post_json({"command": "not allowed"})
            self.assertEqual(code, 400)
            self.assertEqual(body["errorCode"], "invalid_request")
            self.assertTrue(body["requestId"])
            code, body = srv.post_json(
                {"command": "status"},
                token="x" * 24,
            )
            self.assertEqual(code, 401)
            self.assertEqual(body["errorCode"], "auth_failed")
            self.assertTrue(body["requestId"])

    def test_output_is_capped_and_marked_when_it_exceeds_the_limit(self):
        """Cap stdout and mark the reply when it is truncated."""
        fake = make_fake(
            "#!/bin/sh\npython3 -c 'print(\"x\" * 5000000)'\nexit 0\n"
        )
        with ProxyServer(
            {"BSK_PROXY_TOKEN": "t" * 24},
            fake_bsk=fake,
        ) as srv:
            _, body = srv.post_json({"command": "status"})
            self.assertTrue(body["ok"])
            self.assertTrue(body["stdoutTruncated"])
            self.assertLessEqual(
                len(body["stdout"]),
                4 * 1024 * 1024,
            )

    def test_borrow_unknown_outcome_is_forwarded_and_audited(self):
        """Forward borrow_outcome_unknown and audit the tab id."""
        log_dir = Path(tempfile.mkdtemp())
        log_file = log_dir / "audit.log"
        fake = make_fake(
            "#!/bin/sh\n"
            'printf \'%s\\n\' \'{"code":"borrow_outcome_unknown",'
            '"message":"the tab may have moved",'
            '"hint":"inspect tabs before retrying",'
            '"exit_code":4,"data":{"effect_state":"unknown",'
            '"dispatched":true}}\'\n'
            "exit 4\n"
        )
        env = {
            "BSK_PROXY_TOKEN": "t" * 24,
            "BSK_LOG_FILE": str(log_file),
        }
        with ProxyServer(env, fake_bsk=fake) as srv:
            code, body = srv.post_json(
                {
                    "command": "tab borrow",
                    "sessionId": "s1",
                    "tabId": 7,
                }
            )
            self.assertEqual(code, 200)
            self.assertFalse(body["ok"])
            self.assertEqual(
                body["errorCode"],
                "borrow_outcome_unknown",
            )
            self.assertEqual(body["message"], "the tab may have moved")
            self.assertEqual(body["hint"], "inspect tabs before retrying")
            self.assertEqual(body["details"]["effect_state"], "unknown")
            self.assertEqual(body["effectState"], "unknown")
            self.assertIs(body["dispatched"], True)
            self.assertEqual(body["bskError"]["exit_code"], 4)
            self.assertTrue(body["requestId"])
        entry = json.loads(
            log_file.read_text().strip().splitlines()[-1].split(" ", 1)[1]
        )
        self.assertEqual(entry["command"], "tab borrow")
        self.assertEqual(entry["targetId"], "7")
        self.assertEqual(entry["errorCode"], "borrow_outcome_unknown")


if __name__ == "__main__":
    unittest.main()
