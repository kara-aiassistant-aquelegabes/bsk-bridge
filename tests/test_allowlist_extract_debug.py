"""Command allowlist tests for extraction and network debug."""

import unittest

from bsk_bridge.commands import build_argv
from bsk_bridge.validation import BadRequestError


class ExtractDebugAllowlistTest(unittest.TestCase):
    """Check extract and debug builders and their bounds."""

    def test_extract_table_requires_exactly_one_target(self):
        """Require one of selector or target for extract table."""
        with self.assertRaises(BadRequestError):
            build_argv("extract table", {"sessionId": "s1"})
        with self.assertRaises(BadRequestError):
            build_argv(
                "extract table",
                {"sessionId": "s1", "selector": "#a", "target": "t"},
            )
        argv = build_argv(
            "extract table",
            {"sessionId": "s1", "selector": "#a"},
        )
        self.assertEqual(
            argv,
            [
                "extract",
                "table",
                "--session",
                "s1",
                "--selector",
                "#a",
                "--format",
                "json",
            ],
        )

    def test_extract_table_refuses_csv_because_it_writes_on_the_host(self):
        """Refuse the CSV form that writes on the browser host."""
        with self.assertRaises(BadRequestError) as ctx:
            build_argv(
                "extract table",
                {"sessionId": "s1", "selector": "#a", "format": "csv"},
            )
        self.assertIn("csv", str(ctx.exception))

    def test_extract_discover_takes_only_a_session(self):
        """Build extract discover with the session id."""
        self.assertEqual(
            build_argv("extract discover", {"sessionId": "s1"}),
            ["extract", "discover", "--session", "s1"],
        )

    def test_debug_start_requires_a_name(self):
        """Require a name for debug start."""
        with self.assertRaises(BadRequestError):
            build_argv("debug start", {"sessionId": "s1"})
        self.assertEqual(
            build_argv(
                "debug start",
                {"sessionId": "s1", "name": "checkout"},
            ),
            ["debug", "start", "--session", "s1", "--name", "checkout"],
        )

    def test_debug_request_defaults_to_the_response_body(self):
        """Default the debug request part to response."""
        self.assertEqual(
            build_argv(
                "debug request",
                {"sessionId": "s1", "requestId": "r1"},
            ),
            [
                "debug",
                "request",
                "r1",
                "--session",
                "s1",
                "--part",
                "response",
            ],
        )

    def test_debug_request_carries_a_json_pointer(self):
        """Forward a JSON pointer to debug request."""
        argv = build_argv(
            "debug request",
            {
                "sessionId": "s1",
                "requestId": "r1",
                "part": "response",
                "pointer": "/items/0/name",
            },
        )
        self.assertEqual(argv[-2:], ["--pointer", "/items/0/name"])

    def test_debug_request_rejects_an_unknown_part(self):
        """Reject a debug request part outside the allowlist."""
        with self.assertRaises(BadRequestError):
            build_argv(
                "debug request",
                {"sessionId": "s1", "requestId": "r1", "part": "body"},
            )

    def test_debug_requests_filters_are_optional(self):
        """Forward the optional URL filter to debug requests."""
        self.assertEqual(
            build_argv(
                "debug requests",
                {"sessionId": "s1", "url": "/api/"},
            ),
            ["debug", "requests", "--session", "s1", "--url", "/api/"],
        )

    def test_debug_requests_passes_native_filters(self):
        """Forward every native filter and bound to debug requests."""
        argv = build_argv(
            "debug requests",
            {
                "sessionId": "s1",
                "method": "POST",
                "resourceType": "xhr",
                "status": 200,
                "state": "complete",
                "kind": "business",
                "url": "/api/",
                "fields": ["status", "duration_ms"],
                "limit": 20,
                "budget": 32768,
                "since": 12,
            },
        )
        self.assertEqual(
            argv,
            [
                "debug",
                "requests",
                "--session",
                "s1",
                "--kind",
                "business",
                "--url",
                "/api/",
                "--method",
                "POST",
                "--resource-type",
                "xhr",
                "--state",
                "complete",
                "--fields",
                "status,duration_ms",
                "--status",
                "200",
                "--limit",
                "20",
                "--budget",
                "32768",
                "--since",
                "12",
            ],
        )
        with self.assertRaises(BadRequestError):
            build_argv("debug requests", {"sessionId": "s1", "status": 99})
        with self.assertRaises(BadRequestError):
            build_argv("debug requests", {"sessionId": "s1", "limit": 101})
        with self.assertRaises(BadRequestError):
            build_argv("debug requests", {"sessionId": "s1", "budget": 100})

    def test_debug_request_adds_metadata_and_slice_bounds(self):
        """Forward part, maxChars and offset to debug request."""
        self.assertEqual(
            build_argv(
                "debug request",
                {"sessionId": "s1", "requestId": "r1", "part": "metadata"},
            ),
            [
                "debug",
                "request",
                "r1",
                "--session",
                "s1",
                "--part",
                "metadata",
            ],
        )
        self.assertEqual(
            build_argv(
                "debug request",
                {
                    "sessionId": "s1",
                    "requestId": "r1",
                    "maxChars": 100,
                    "offset": 50,
                },
            ),
            [
                "debug",
                "request",
                "r1",
                "--session",
                "s1",
                "--part",
                "response",
                "--max-chars",
                "100",
                "--offset",
                "50",
            ],
        )
        with self.assertRaises(BadRequestError):
            build_argv(
                "debug request",
                {"sessionId": "s1", "requestId": "r1", "maxChars": 0},
            )


if __name__ == "__main__":
    unittest.main()
