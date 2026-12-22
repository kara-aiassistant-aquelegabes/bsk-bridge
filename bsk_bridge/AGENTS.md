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
| `_open` | 23-49 | `body: Mapping[str, object]` | Open a URL in the session's browser. |
| `_navigate` | 52-66 | `body: Mapping[str, object]` | Navigate the current session to a URL. |
| `_sync` | 69-80 | `body: Mapping[str, object]` | Build the target-policy cooperation sync command. |
| `_screenshot` | 83-92 | `body: Mapping[str, object]` | Build a screenshot request for the session. |
| `_optional_target_args` | 95-109 | `body: Mapping[str, object]` | Return the selector or ref flag and its value, or None. |
| `_target_args` | 112-117 | `body: Mapping[str, object]` | Return the selector or ref flag and require one target. |
| `_append_action_options` | 120-133 | `args: list[str], body: Mapping[str, object]` | Append the optional context, expectation and JSON options. |
| `_click` | 136-142 | `body: Mapping[str, object]` | Build a click command from a selector or a VOM reference. |
| `_fill` | 145-156 | `body: Mapping[str, object]` | Build a fill command from a selector or a VOM reference. |
| `_press` | 159-173 | `body: Mapping[str, object]` | Build a key press command with an optional target. |
| `_read` | 176-203 | `body: Mapping[str, object]` | Build a structured read command. |
| `_extract_discover` | 206-209 | `body: Mapping[str, object]` | Build the extraction discovery command. |
| `_extract_table` | 212-233 | `body: Mapping[str, object]` | Build a JSON table extraction command. |
| `_session_start` | 236-250 | `body: Mapping[str, object]` | Start a new browser session with a JSON reply. |
| `_session_list` | 253-255 | `body: Mapping[str, object]` | List sessions, optionally with the JSON envelope. |
| `_session_stop` | 258-260 | `body: Mapping[str, object]` | Stop one session by id. |
| `_close` | 263-273 | `body: Mapping[str, object]` | Close the current session, a session or a scope. |
| `_close_session` | 276-278 | `body: Mapping[str, object]` | Close one session by id. |
| `_observe` | 281-284 | `body: Mapping[str, object]` | Observe the current page of a session. |
| `_doctor` | 287-289 | `body: Mapping[str, object]` | Run the bsk compatibility checks. |
| `_status` | 292-294 | `body: Mapping[str, object]` | Read the daemon status. |
| `_version` | 297-299 | `body: Mapping[str, object]` | Read the bsk CLI version. |
| `_browsers` | 302-304 | `body: Mapping[str, object]` | List connected browsers. |
| `_logs` | 307-311 | `body: Mapping[str, object]` | Read the daemon log tail with the line cap applied. |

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

### `commands_scroll.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_delta_arg` | 24-32 | `body: Mapping[str, object], field: str` | Return a validated delta as stripped text, or '' when zero. |
| `_modifiers_arg` | 35-47 | `body: Mapping[str, object]` | Return the normalised modifier list, refusing unknown tokens. |
| `_wheel` | 50-82 | `body: Mapping[str, object]` | Build a mouse wheel scroll command for a session. |

### `commands_tabs.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `tabs` | 12-14 | `body: Mapping[str, object]` | List the tabs visible to a session. |
| `_tab_borrow` | 17-30 | `body: Mapping[str, object]` | Borrow a user tab into the session's Agent Window. |
| `_tab_return` | 33-42 | `body: Mapping[str, object]` | Return a borrowed user tab to its origin window. |

### `commands.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `build_argv` | 112-123 | `command: str, body: Mapping[str, object]` | Turn a request body into an argv for bsk. |

### `config.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_require_int` | 72-86 | `raw: Mapping[str, object], name: str, low: int, high: int` | Read one integer from config.json and check its range. |
| `load_app_config` | 89-121 | `path: Path \| None = None` | Load and validate the fixed limits from config.json. |
| `load_env_file` | 124-160 | `path: Path` | Parse a KEY=VALUE file. |
| `_lookup` | 163-172 | `env: Mapping[str, str], file_values: Mapping[str, str], name: str, default: str` | Resolve one setting: non-empty environment wins over the file. |
| `_parse_int` | 175-183 | `name: str, raw: str, low: int, high: int` | Parse one environment setting as an integer in range. |
| `build_runtime_config` | 186-218 | `app: AppConfig, env: Mapping[str, str] \| None = None, env_file: Path \| None = None` | Merge defaults, .env and environment into validated settings. |

### `open_recovery.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_strings_in` | 25-36 | `value: object` | Yield every string held by one reply field, at any depth. |
| `_has_observation_marker` | 39-51 | `reply: Mapping[str, object]` | Report whether a failed open carries the observation marker. |
| `_parse_sessions` | 54-88 | `reply: Mapping[str, object]` | Parse a session list reply into session_id to browser id. |
| `_new_session_id` | 91-109 | `snapshot: dict[str, str \| None], current: dict[str, str \| None], browser: str \| None` | Return the one session absent from the snapshot, or None. |
| `_recovery_sync_args` | 112-123 | `body: Mapping[str, object], session_id: str` | Build the one cooperate sync used to recover a session. |
| `_duration_ms` | 126-131 | `reply: Mapping[str, object]` | Return a reply duration in milliseconds, or zero when absent. |
| `_session_snapshot` | 134-139 | `runner: BskRunner` | Read the sessions before open, or None when unreadable. |
| `run_open_with_recovery` | 142-185 | `body: Mapping[str, object], argv: Sequence[str], runner: BskRunner` | Run open and recover one created session after the marker. |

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
| `BridgeServer.__init__` | 23-32 | `self, server_address: tuple[str, int], runner: BskRunner, token: str` | Bind the server settings and the request handler class. |
| `ProxyHandler._bridge` | 43-46 | `self` | Return the typed bridge server for this request. |
| `ProxyHandler.log_message` | 48-50 | `self, format: str, *args: object` | Suppress the default per-request stderr log. |
| `ProxyHandler._json` | 52-61 | `self, status: int, payload: Mapping[str, object]` | Write one JSON response and close the connection. |
| `ProxyHandler._error` | 63-71 | `self, status: int, error: str, error_code: str, request_id: str` | Write one proxy-level error response. |
| `ProxyHandler._error_payload` | 73-85 | `self, error: str, error_code: str, request_id: str` | Build one proxy-level error payload. |
| `ProxyHandler._authorized` | 87-93 | `self` | Check the bearer token in constant time. |
| `ProxyHandler.do_GET` | 95-108 | `self` | Answer the unauthenticated health probe. |
| `ProxyHandler._read_body` | 110-145 | `self, request_id: str` | Parse the request body or write the appropriate error. |
| `ProxyHandler._audit` | 147-167 | `self, request_id: str, command: str, body: Mapping[str, object], result: Mapping[str, object]` | Record one completed call without page text or payloads. |
| `ProxyHandler._tab_preflight` | 169-204 | `self, command: str, body: Mapping[str, object], request_id: str` | Check task-tab ownership before the requested command runs. |
| `ProxyHandler.do_POST` | 206-257 | `self` | Run one allowlisted command for an authenticated caller. |
| `create_server` | 260-266 | `address: tuple[str, int], runner: BskRunner, token: str` | Create the bridge server for one runtime configuration. |

### `validation.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_clean_flagless` | 28-37 | `value: object, field: str, limit: int` | Validate one value passed as its own argv element. |
| `flagless` | 40-49 | `body: Mapping[str, object], field: str, limit: int = 2048` | Return a required value that must not read as a flag. |
| `optional_flagless` | 52-61 | `body: Mapping[str, object], field: str, limit: int = 2048` | Return an optional value, refusing one that reads as a flag. |
| `sid` | 64-72 | `body: Mapping[str, object]` | Return a validated session id. |
| `optional_sid` | 75-80 | `body: Mapping[str, object]` | Return a validated session id when the body carries one. |
| `tab_id` | 83-100 | `body: Mapping[str, object]` | Return a positive 64-bit browser tab id. |
| `optional_tab_id` | 103-108 | `body: Mapping[str, object]` | Return a validated tab id when the body carries one. |
| `tab_args` | 111-122 | `body: Mapping[str, object]` | Return the --tab-id flag when the body targets one task tab. |
| `sess` | 125-131 | `body: Mapping[str, object], base: Sequence[str]` | Append the optional session argument to one command argv. |
| `text_arg` | 134-149 | `body: Mapping[str, object], field: str, limit: int = 2048` | Return free text that may be empty but not read as a flag. |
| `csv_arg` | 152-169 | `body: Mapping[str, object], field: str, limit: int = 512` | Return an optional comma-separated filter. |
| `with_json` | 172-177 | `args: Sequence[str], body: Mapping[str, object]` | Append --json when the caller asks for the JSON envelope. |
| `json_arg` | 180-192 | `body: Mapping[str, object], field: str` | Return one JSON payload re-serialised as a compact argument. |
| `bounded_int` | 195-208 | `body: Mapping[str, object], field: str, low: int, high: int` | Read an integer from the body and check its bounds. |
| `bounded_number` | 211-239 | `body: Mapping[str, object], field: str, low: float, high: float` | Read a finite number from the body and check its bounds. |
<!-- agents-index:end -->
