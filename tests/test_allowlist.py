"""Tests for the command allowlist: refusals, argument validation, argv shape."""

import importlib.util
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def load_module():
    spec = importlib.util.spec_from_file_location("bsk_pyproxy", REPO / "bsk-pyproxy.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["bsk_pyproxy"] = module
    spec.loader.exec_module(module)
    return module


proxy = load_module()


class AllowlistTest(unittest.TestCase):
    def test_unknown_command_is_refused(self):
        with self.assertRaises(proxy.BadRequest) as ctx:
            proxy.build_argv("rm -rf /", {})
        self.assertIn("unknown command", str(ctx.exception))

    def test_open_requires_url(self):
        with self.assertRaises(proxy.BadRequest) as ctx:
            proxy.build_argv("open", {"noFocus": 1})
        self.assertEqual(str(ctx.exception), "'url' is required")

    def test_open_builds_the_expected_argv(self):
        argv = proxy.build_argv(
            "open",
            {"url": "https://example.com", "noFocus": 1, "scope": "s1", "browser": "abc"},
        )
        self.assertEqual(
            argv,
            ["--scope", "s1", "open", "https://example.com", "--no-focus", "--browser", "abc"],
        )

    def test_open_without_scope_puts_url_first(self):
        argv = proxy.build_argv("open", {"url": "https://example.com"})
        self.assertEqual(argv, ["open", "https://example.com"])

    def test_navigate_passes_context_and_observation(self):
        argv = proxy.build_argv("navigate", {"url": "u", "context": "c", "observation": "o"})
        self.assertEqual(argv, ["navigate", "u", "--context", "c", "--observation", "o"])

    def test_close_session_requires_session_id(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("close session", {})
        self.assertEqual(proxy.build_argv("close session", {"sessionId": "s"}), ["close", "--session", "s"])

    def test_logs_caps_the_line_count(self):
        argv = proxy.build_argv("logs", {"lines": 9999})
        self.assertEqual(argv, ["logs", "--lines", "200"])

    def test_logs_rejects_a_non_numeric_count(self):
        with self.assertRaises(ValueError):
            proxy.build_argv("logs", {"lines": "many"})

    def test_click_requires_selector(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("click", {"sessionId": "s"})

    def test_fill_requires_a_value_even_when_empty(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("fill", {"sessionId": "s", "selector": "x"})
        self.assertEqual(
            proxy.build_argv("fill", {"sessionId": "s", "selector": "x", "value": ""}),
            ["fill", "--session", "s", "--selector", "x", "--value", ""],
        )

    def test_no_command_accepts_a_shell_metacharacter_as_a_command(self):
        for name in ("open; rm -rf /", "$(id)", "`id`", "status\nrm"):
            with self.assertRaises(proxy.BadRequest):
                proxy.build_argv(name, {"url": "x"})

    # ------------------------------------------------- read / extract / debug

    def test_open_can_ask_for_the_json_envelope(self):
        argv = proxy.build_argv("open", {"url": "u", "json": 1, "compact": 1})
        self.assertEqual(argv, ["open", "u", "--json", "--compact"])

    def test_sync_can_ask_for_a_compact_delta(self):
        argv = proxy.build_argv("sync", {"sessionId": "s1", "compact": 1})
        self.assertEqual(argv, ["cooperate", "sync", "--json", "--session", "s1", "--compact"])

    def test_read_builds_the_expected_argv(self):
        argv = proxy.build_argv(
            "read",
            {"sessionId": "s1", "selector": "#x", "fields": [{"key": "text", "read": "text"}]},
        )
        self.assertEqual(
            argv,
            ["read", "--session", "s1", "--selector", "#x",
             "--fields-json", '[{"key":"text","read":"text"}]'],
        )

    def test_read_accepts_fields_as_json_text(self):
        argv = proxy.build_argv("read", {"sessionId": "s1", "fields": '[{"key":"a","read":"text"}]'})
        self.assertIn('--fields-json', argv)
        self.assertIn('[{"key":"a","read":"text"}]', argv)

    def test_read_refuses_malformed_fields_json(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("read", {"sessionId": "s1", "fields": "{not json"})

    def test_read_refuses_a_selector_and_a_ref_together(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("read", {"sessionId": "s1", "selector": "#x", "ref": "@e1"})

    def test_read_requires_a_session(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("read", {"selector": "#x"})

    def test_a_value_that_looks_like_a_flag_is_refused(self):
        cases = (
            ("read", "selector", "--out=x"),
            ("read", "ref", "-e1"),
            ("debug request", "pointer", "-x"),
            ("debug start", "name", "--force"),
            ("extract table", "selector", "-t"),
        )
        for command, field, value in cases:
            body = {"sessionId": "s1", "requestId": "r1", field: value}
            with self.assertRaises(proxy.BadRequest):
                proxy.build_argv(command, body)

    def test_a_session_id_must_not_look_like_a_flag(self):
        for bad in ("-s", "s 1", "s;1", ""):
            with self.assertRaises(proxy.BadRequest):
                proxy.build_argv("debug stop", {"sessionId": bad})

    def test_extract_table_requires_exactly_one_target(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("extract table", {"sessionId": "s1"})
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("extract table", {"sessionId": "s1", "selector": "#a", "target": "t"})
        argv = proxy.build_argv("extract table", {"sessionId": "s1", "selector": "#a"})
        self.assertEqual(
            argv, ["extract", "table", "--session", "s1", "--selector", "#a", "--format", "json"]
        )

    def test_extract_table_refuses_csv_because_it_writes_on_the_host(self):
        with self.assertRaises(proxy.BadRequest) as ctx:
            proxy.build_argv("extract table", {"sessionId": "s1", "selector": "#a", "format": "csv"})
        self.assertIn("csv", str(ctx.exception))

    def test_extract_discover_takes_only_a_session(self):
        self.assertEqual(
            proxy.build_argv("extract discover", {"sessionId": "s1"}),
            ["extract", "discover", "--session", "s1"],
        )

    def test_debug_start_requires_a_name(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("debug start", {"sessionId": "s1"})
        self.assertEqual(
            proxy.build_argv("debug start", {"sessionId": "s1", "name": "checkout"}),
            ["debug", "start", "--session", "s1", "--name", "checkout"],
        )

    def test_debug_request_defaults_to_the_response_body(self):
        self.assertEqual(
            proxy.build_argv("debug request", {"sessionId": "s1", "requestId": "r1"}),
            ["debug", "request", "r1", "--session", "s1", "--part", "response"],
        )

    def test_debug_request_carries_a_json_pointer(self):
        argv = proxy.build_argv(
            "debug request",
            {"sessionId": "s1", "requestId": "r1", "part": "response", "pointer": "/items/0/name"},
        )
        self.assertEqual(argv[-2:], ["--pointer", "/items/0/name"])

    def test_debug_request_rejects_an_unknown_part(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("debug request", {"sessionId": "s1", "requestId": "r1", "part": "body"})

    def test_debug_requests_filters_are_optional(self):
        self.assertEqual(
            proxy.build_argv("debug requests", {"sessionId": "s1", "url": "/api/"}),
            ["debug", "requests", "--session", "s1", "--url", "/api/"],
        )

    # ------------------------------------------------- refs, contexts, dialogs

    def test_click_accepts_a_reference_instead_of_a_selector(self):
        self.assertEqual(
            proxy.build_argv("click", {"sessionId": "s1", "ref": "@e7"}),
            ["click", "--session", "s1", "--ref", "@e7"],
        )
        self.assertEqual(
            proxy.build_argv("click", {"sessionId": "s1", "ref": "e7"}),
            ["click", "--session", "s1", "--ref", "e7"],
        )

    def test_click_requires_exactly_one_target(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("click", {"sessionId": "s1", "selector": "#a", "ref": "@e1"})
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("click", {"sessionId": "s1", "ref": "#not-a-ref"})
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("click", {"sessionId": "s1", "ref": "--ref"})

    def test_fill_accepts_a_reference(self):
        self.assertEqual(
            proxy.build_argv("fill", {"sessionId": "s1", "ref": "@e2", "value": "ok"}),
            ["fill", "--session", "s1", "--ref", "@e2", "--value", "ok"],
        )

    def test_click_and_fill_forward_context_expectations_and_json(self):
        argv = proxy.build_argv(
            "click",
            {
                "sessionId": "s1",
                "ref": "@e3",
                "contextId": "ctx-1",
                "expect": [{"target": "#price", "field": "text", "equals": "$10"}],
                "json": 1,
            },
        )
        self.assertEqual(
            argv,
            [
                "click", "--session", "s1", "--ref", "@e3",
                "--context", "ctx-1",
                "--expect", '[{"target":"#price","field":"text","equals":"$10"}]',
                "--json",
            ],
        )
        fill = proxy.build_argv(
            "fill",
            {"sessionId": "s1", "selector": "#name", "value": "x", "contextId": "ctx-1"},
        )
        self.assertEqual(
            fill,
            ["fill", "--session", "s1", "--selector", "#name", "--value", "x",
             "--context", "ctx-1"],
        )

    def test_read_accepts_bounds_and_context(self):
        argv = proxy.build_argv(
            "read",
            {"sessionId": "s1", "selector": ".row", "maxNodes": 50, "timeoutMs": 500,
             "contextId": "ctx-1"},
        )
        self.assertEqual(
            argv,
            ["read", "--session", "s1", "--selector", ".row",
             "--max-nodes", "50", "--timeout-ms", "500", "--context", "ctx-1"],
        )
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("read", {"sessionId": "s1", "maxNodes": 0})

    def test_dialog_commands_build_the_expected_argv(self):
        self.assertEqual(
            proxy.build_argv("dialog status", {"sessionId": "s1"}),
            ["dialog", "status", "--session", "s1", "--json"],
        )
        self.assertEqual(
            proxy.build_argv("dialog accept", {"sessionId": "s1", "dialogId": "d1"}),
            ["dialog", "accept", "d1", "--session", "s1", "--json"],
        )
        self.assertEqual(
            proxy.build_argv(
                "dialog accept", {"sessionId": "s1", "dialogId": "d1", "text": ""}
            ),
            ["dialog", "accept", "d1", "--session", "s1", "--text", "", "--json"],
        )
        self.assertEqual(
            proxy.build_argv(
                "dialog dismiss", {"sessionId": "s1", "dialogId": "d1"}
            ),
            ["dialog", "dismiss", "d1", "--session", "s1", "--json"],
        )

    def test_operation_commands_build_the_expected_argv(self):
        self.assertEqual(
            proxy.build_argv("operation await", {"sessionId": "s1", "operationId": "op-1"}),
            ["operation", "await", "op-1", "--session", "s1", "--json"],
        )
        self.assertEqual(
            proxy.build_argv(
                "operation await",
                {"sessionId": "s1", "operationId": "op-1", "waitMs": 5000},
            ),
            ["operation", "await", "op-1", "--session", "s1",
             "--wait-ms", "5000", "--json"],
        )
        self.assertEqual(
            proxy.build_argv(
                "operation cancel", {"sessionId": "s1", "operationId": "op-1"}
            ),
            ["operation", "cancel", "op-1", "--session", "s1", "--json"],
        )
        for bad in (-1, 60001, "soon"):
            with self.assertRaises(proxy.BadRequest):
                proxy.build_argv(
                    "operation await",
                    {"sessionId": "s1", "operationId": "op-1", "waitMs": bad},
                )

    def test_dialog_and_operation_ids_are_validated(self):
        for command, field in (
            ("dialog accept", "dialogId"),
            ("dialog dismiss", "dialogId"),
            ("operation await", "operationId"),
            ("operation cancel", "operationId"),
        ):
            with self.assertRaises(proxy.BadRequest):
                proxy.build_argv(command, {"sessionId": "s1", field: "-x"})
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv(
                "dialog accept", {"sessionId": "s1", "dialogId": "d1", "text": "--x"}
            )
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("dialog status", {"sessionId": "-sessions"})

    # ------------------------------------------------- JSON flags and recovery

    def test_json_can_be_requested_on_listing_commands(self):
        self.assertEqual(proxy.build_argv("browsers", {}), ["browsers"])
        self.assertEqual(proxy.build_argv("browsers", {"json": 1}), ["browsers", "--json"])
        self.assertEqual(
            proxy.build_argv("session list", {"json": 1}),
            ["session", "list", "--json"],
        )
        self.assertEqual(
            proxy.build_argv("tabs", {"sessionId": "s1", "json": 1}),
            ["tab", "list", "--session", "s1", "--json"],
        )
        self.assertEqual(proxy.build_argv("status", {"json": 1}), ["status", "--json"])
        self.assertEqual(proxy.build_argv("doctor", {"json": 1}), ["doctor", "--json"])

    def test_close_accepts_a_scope_but_not_both_identifiers(self):
        self.assertEqual(proxy.build_argv("close", {"scope": "run-1"}), ["close", "--scope", "run-1"])
        self.assertEqual(
            proxy.build_argv("close", {"sessionId": "s1"}), ["close", "--session", "s1"]
        )
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("close", {"sessionId": "s1", "scope": "run-1"})
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("close", {"scope": "--all"})

    def test_session_stop_validates_the_session(self):
        self.assertEqual(
            proxy.build_argv("session stop", {"sessionId": "s1"}), ["session", "stop", "s1"]
        )
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("session stop", {"sessionId": "--all"})

    # ------------------------------------------------- debug filters and bounds

    def test_debug_requests_passes_native_filters(self):
        argv = proxy.build_argv(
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
                "debug", "requests", "--session", "s1",
                "--kind", "business", "--url", "/api/", "--method", "POST",
                "--resource-type", "xhr", "--state", "complete",
                "--fields", "status,duration_ms",
                "--status", "200", "--limit", "20", "--budget", "32768",
                "--since", "12",
            ],
        )
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("debug requests", {"sessionId": "s1", "status": 99})
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("debug requests", {"sessionId": "s1", "limit": 101})
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("debug requests", {"sessionId": "s1", "budget": 100})

    def test_debug_request_adds_metadata_and_slice_bounds(self):
        self.assertEqual(
            proxy.build_argv(
                "debug request",
                {"sessionId": "s1", "requestId": "r1", "part": "metadata"},
            ),
            ["debug", "request", "r1", "--session", "s1", "--part", "metadata"],
        )
        self.assertEqual(
            proxy.build_argv(
                "debug request",
                {"sessionId": "s1", "requestId": "r1", "maxChars": 100, "offset": 50},
            ),
            ["debug", "request", "r1", "--session", "s1", "--part", "response",
             "--max-chars", "100", "--offset", "50"],
        )
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("debug request", {"sessionId": "s1", "requestId": "r1", "maxChars": 0})

    def test_open_and_navigate_refuse_flag_shaped_values(self):
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("open", {"url": "--browser"})
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("open", {"url": "https://example.com", "scope": "--scope"})
        with self.assertRaises(proxy.BadRequest):
            proxy.build_argv("navigate", {"url": "https://example.com", "context": "-c"})


if __name__ == "__main__":
    unittest.main()
