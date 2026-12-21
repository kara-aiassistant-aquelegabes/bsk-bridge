# bsk_bridge

<!-- agents-index:begin -->
## Index

### `app.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `main` | 18-44 | none | Load configuration, start the server and return an exit code. |

### `commands_core.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_open` | 23-41 | `body: Mapping[str, object]` | Open a URL in the session's browser. |
| `_navigate` | 44-58 | `body: Mapping[str, object]` | Navigate the current session to a URL. |
| `_sync` | 61-72 | `body: Mapping[str, object]` | Build the target-policy cooperation sync command. |
| `_screenshot` | 75-84 | `body: Mapping[str, object]` | Build a screenshot request for the session. |
| `_optional_target_args` | 87-101 | `body: Mapping[str, object]` | Return the selector or ref flag and its value, or None. |
| `_target_args` | 104-109 | `body: Mapping[str, object]` | Return the selector or ref flag and require one target. |
| `_append_action_options` | 112-125 | `args: list[str], body: Mapping[str, object]` | Append the optional context, expectation and JSON options. |
| `_click` | 128-134 | `body: Mapping[str, object]` | Build a click command from a selector or a VOM reference. |
| `_fill` | 137-148 | `body: Mapping[str, object]` | Build a fill command from a selector or a VOM reference. |
| `_press` | 151-165 | `body: Mapping[str, object]` | Build a key press command with an optional target. |
| `_read` | 168-195 | `body: Mapping[str, object]` | Build a structured read command. |
| `_extract_discover` | 198-201 | `body: Mapping[str, object]` | Build the extraction discovery command. |
| `_extract_table` | 204-225 | `body: Mapping[str, object]` | Build a JSON table extraction command. |
| `_session_start` | 228-230 | `body: Mapping[str, object]` | Start a new browser session with a JSON reply. |
| `_session_list` | 233-235 | `body: Mapping[str, object]` | List sessions, optionally with the JSON envelope. |
| `_session_stop` | 238-240 | `body: Mapping[str, object]` | Stop one session by id. |
| `_close` | 243-253 | `body: Mapping[str, object]` | Close the current session, a session or a scope. |
| `_close_session` | 256-258 | `body: Mapping[str, object]` | Close one session by id. |
| `_observe` | 261-264 | `body: Mapping[str, object]` | Observe the current page of a session. |
| `_doctor` | 267-269 | `body: Mapping[str, object]` | Run the bsk compatibility checks. |
| `_status` | 272-274 | `body: Mapping[str, object]` | Read the daemon status. |
| `_version` | 277-279 | `body: Mapping[str, object]` | Read the bsk CLI version. |
| `_browsers` | 282-284 | `body: Mapping[str, object]` | List connected browsers. |
| `_logs` | 287-291 | `body: Mapping[str, object]` | Read the daemon log tail with the line cap applied. |

### `commands_debug.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_debug_start` | 26-33 | `body: Mapping[str, object]` | Start a network debug capture for a session. |
| `_debug_requests` | 36-64 | `body: Mapping[str, object]` | List captured requests with the native filters. |
| `_debug_request` | 67-87 | `body: Mapping[str, object]` | Read one captured request part with optional slicing. |
| `_debug_stop` | 90-96 | `body: Mapping[str, object]` | Stop the network debug capture for a session. |

### `commands_dialogs.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_dialog_status` | 10-12 | `body: Mapping[str, object]` | Read pending native dialogs for a session. |
| `_dialog_accept` | 15-27 | `body: Mapping[str, object]` | Decide a pending dialog with an optional prompt text. |
| `_dialog_dismiss` | 30-39 | `body: Mapping[str, object]` | Dismiss a pending dialog. |
| `_operation_await` | 42-54 | `body: Mapping[str, object]` | Retrieve the original result of a suspended operation. |
| `_operation_cancel` | 57-66 | `body: Mapping[str, object]` | Cancel an outstanding operation. |

### `commands_tabs.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `tabs` | 12-14 | `body: Mapping[str, object]` | List the tabs visible to a session. |
| `_tab_borrow` | 17-30 | `body: Mapping[str, object]` | Borrow a user tab into the session's Agent Window. |
| `_tab_return` | 33-42 | `body: Mapping[str, object]` | Return a borrowed user tab to its origin window. |

### `commands.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `build_argv` | 109-120 | `command: str, body: Mapping[str, object]` | Turn a request body into an argv for bsk. |

### `config.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_require_int` | 72-86 | `raw: Mapping[str, object], name: str, low: int, high: int` | Read one integer from config.json and check its range. |
| `load_app_config` | 89-121 | `path: Path \| None = None` | Load and validate the fixed limits from config.json. |
| `load_env_file` | 124-160 | `path: Path` | Parse a KEY=VALUE file. |
| `_lookup` | 163-172 | `env: Mapping[str, str], file_values: Mapping[str, str], name: str, default: str` | Resolve one setting: non-empty environment wins over the file. |
| `_parse_int` | 175-183 | `name: str, raw: str, low: int, high: int` | Parse one environment setting as an integer in range. |
| `build_runtime_config` | 186-218 | `app: AppConfig, env: Mapping[str, str] \| None = None, env_file: Path \| None = None` | Merge defaults, .env and environment into validated settings. |

### `runner.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_decode_limited` | 25-29 | `raw: bytes, limit: int` | Decode child output with a hard cap. |
| `_apply_bsk_error` | 32-51 | `parsed: Mapping[str, object], result: Reply` | Copy bsk's structured error fields into the proxy reply. |
| `tab_check_args` | 57-67 | `session_id: str` | Build the agent-scoped tab list used as ownership preflight. |
| `owned_tab_ids` | 70-103 | `reply: Mapping[str, object]` | Return the agent-owned tab ids from a tab list reply. |
| `BskRunner.__init__` | 109-113 | `self, config: RuntimeConfig` | Store the runtime configuration and start the counters. |
| `BskRunner.bsk_cmd` | 115-118 | `self` | Return the configured bsk executable path. |
| `BskRunner.limits` | 120-123 | `self` | Return the fixed request, timeout and output limits. |
| `BskRunner.run` | 125-142 | `self, args: Sequence[str]` | Run bsk once. |
| `BskRunner._execute` | 144-237 | `self, args: Sequence[str]` | Start the child, capture output and build the reply. |
| `BskRunner._truncation_flags` | 239-250 | `self, stdout_truncated: bool, stderr_truncated: bool` | Return the truncation markers that apply to this reply. |
| `BskRunner.audit` | 252-265 | `self, entry: Mapping[str, object]` | Append one JSON line to the audit log when configured. |

### `server.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `BridgeServer.__init__` | 22-31 | `self, server_address: tuple[str, int], runner: BskRunner, token: str` | Bind the server settings and the request handler class. |
| `ProxyHandler._bridge` | 42-45 | `self` | Return the typed bridge server for this request. |
| `ProxyHandler.log_message` | 47-49 | `self, format: str, *args: object` | Suppress the default per-request stderr log. |
| `ProxyHandler._json` | 51-60 | `self, status: int, payload: Mapping[str, object]` | Write one JSON response and close the connection. |
| `ProxyHandler._error` | 62-70 | `self, status: int, error: str, error_code: str, request_id: str` | Write one proxy-level error response. |
| `ProxyHandler._error_payload` | 72-84 | `self, error: str, error_code: str, request_id: str` | Build one proxy-level error payload. |
| `ProxyHandler._authorized` | 86-92 | `self` | Check the bearer token in constant time. |
| `ProxyHandler.do_GET` | 94-107 | `self` | Answer the unauthenticated health probe. |
| `ProxyHandler._read_body` | 109-144 | `self, request_id: str` | Parse the request body or write the appropriate error. |
| `ProxyHandler._audit` | 146-166 | `self, request_id: str, command: str, body: Mapping[str, object], result: Mapping[str, object]` | Record one completed call without page text or payloads. |
| `ProxyHandler._tab_preflight` | 168-203 | `self, command: str, body: Mapping[str, object], request_id: str` | Check task-tab ownership before the requested command runs. |
| `ProxyHandler.do_POST` | 205-253 | `self` | Run one allowlisted command for an authenticated caller. |
| `create_server` | 256-262 | `address: tuple[str, int], runner: BskRunner, token: str` | Create the bridge server for one runtime configuration. |

### `validation.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_clean_flagless` | 24-33 | `value: object, field: str, limit: int` | Validate one value passed as its own argv element. |
| `flagless` | 36-45 | `body: Mapping[str, object], field: str, limit: int = 2048` | Return a required value that must not read as a flag. |
| `optional_flagless` | 48-57 | `body: Mapping[str, object], field: str, limit: int = 2048` | Return an optional value, refusing one that reads as a flag. |
| `sid` | 60-68 | `body: Mapping[str, object]` | Return a validated session id. |
| `optional_sid` | 71-76 | `body: Mapping[str, object]` | Return a validated session id when the body carries one. |
| `tab_id` | 79-96 | `body: Mapping[str, object]` | Return a positive 64-bit browser tab id. |
| `optional_tab_id` | 99-104 | `body: Mapping[str, object]` | Return a validated tab id when the body carries one. |
| `tab_args` | 107-118 | `body: Mapping[str, object]` | Return the --tab-id flag when the body targets one task tab. |
| `sess` | 121-127 | `body: Mapping[str, object], base: Sequence[str]` | Append the optional session argument to one command argv. |
| `text_arg` | 130-145 | `body: Mapping[str, object], field: str, limit: int = 2048` | Return free text that may be empty but not read as a flag. |
| `csv_arg` | 148-165 | `body: Mapping[str, object], field: str, limit: int = 512` | Return an optional comma-separated filter. |
| `with_json` | 168-173 | `args: Sequence[str], body: Mapping[str, object]` | Append --json when the caller asks for the JSON envelope. |
| `json_arg` | 176-188 | `body: Mapping[str, object], field: str` | Return one JSON payload re-serialised as a compact argument. |
| `bounded_int` | 191-204 | `body: Mapping[str, object], field: str, low: int, high: int` | Read an integer from the body and check its bounds. |
<!-- agents-index:end -->
