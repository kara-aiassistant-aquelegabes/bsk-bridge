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
| `_open` | 22-40 | `body: Mapping[str, object]` | Open a URL in the session's browser. |
| `_navigate` | 43-56 | `body: Mapping[str, object]` | Navigate the current session to a URL. |
| `_sync` | 59-69 | `body: Mapping[str, object]` | Build the target-policy cooperation sync command. |
| `_screenshot` | 72-80 | `body: Mapping[str, object]` | Build a screenshot request for the session. |
| `_optional_target_args` | 83-97 | `body: Mapping[str, object]` | Return the selector or ref flag and its value, or None. |
| `_target_args` | 100-105 | `body: Mapping[str, object]` | Return the selector or ref flag and require one target. |
| `_append_action_options` | 108-121 | `args: list[str], body: Mapping[str, object]` | Append the optional context, expectation and JSON options. |
| `_click` | 124-128 | `body: Mapping[str, object]` | Build a click command from a selector or a VOM reference. |
| `_fill` | 131-140 | `body: Mapping[str, object]` | Build a fill command from a selector or a VOM reference. |
| `_press` | 143-156 | `body: Mapping[str, object]` | Build a key press command with an optional target. |
| `_read` | 159-185 | `body: Mapping[str, object]` | Build a structured read command. |
| `_extract_discover` | 188-190 | `body: Mapping[str, object]` | Build the extraction discovery command. |
| `_extract_table` | 193-213 | `body: Mapping[str, object]` | Build a JSON table extraction command. |
| `_session_start` | 216-218 | `body: Mapping[str, object]` | Start a new browser session with a JSON reply. |
| `_session_list` | 221-223 | `body: Mapping[str, object]` | List sessions, optionally with the JSON envelope. |
| `_session_stop` | 226-228 | `body: Mapping[str, object]` | Stop one session by id. |
| `_close` | 231-241 | `body: Mapping[str, object]` | Close the current session, a session or a scope. |
| `_close_session` | 244-246 | `body: Mapping[str, object]` | Close one session by id. |
| `_observe` | 249-251 | `body: Mapping[str, object]` | Observe the current page of a session. |
| `_doctor` | 254-256 | `body: Mapping[str, object]` | Run the bsk compatibility checks. |
| `_status` | 259-261 | `body: Mapping[str, object]` | Read the daemon status. |
| `_version` | 264-266 | `body: Mapping[str, object]` | Read the bsk CLI version. |
| `_browsers` | 269-271 | `body: Mapping[str, object]` | List connected browsers. |
| `_logs` | 274-278 | `body: Mapping[str, object]` | Read the daemon log tail with the line cap applied. |

### `commands_debug.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_debug_start` | 25-37 | `body: Mapping[str, object]` | Start a network debug capture for a session. |
| `_debug_requests` | 40-67 | `body: Mapping[str, object]` | List captured requests with the native filters. |
| `_debug_request` | 70-96 | `body: Mapping[str, object]` | Read one captured request part with optional slicing. |
| `_debug_stop` | 99-104 | `body: Mapping[str, object]` | Stop the network debug capture for a session. |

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
| `build_argv` | 87-98 | `command: str, body: Mapping[str, object]` | Turn a request body into an argv for bsk. |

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
| `BskRunner.__init__` | 57-61 | `self, config: RuntimeConfig` | Store the runtime configuration and start the counters. |
| `BskRunner.bsk_cmd` | 63-66 | `self` | Return the configured bsk executable path. |
| `BskRunner.limits` | 68-71 | `self` | Return the fixed request, timeout and output limits. |
| `BskRunner.run` | 73-90 | `self, args: Sequence[str]` | Run bsk once. |
| `BskRunner._execute` | 92-185 | `self, args: Sequence[str]` | Start the child, capture output and build the reply. |
| `BskRunner._truncation_flags` | 187-198 | `self, stdout_truncated: bool, stderr_truncated: bool` | Return the truncation markers that apply to this reply. |
| `BskRunner.audit` | 200-213 | `self, entry: Mapping[str, object]` | Append one JSON line to the audit log when configured. |

### `server.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `BridgeServer.__init__` | 22-31 | `self, server_address: tuple[str, int], runner: BskRunner, token: str` | Bind the server settings and the request handler class. |
| `ProxyHandler._bridge` | 42-45 | `self` | Return the typed bridge server for this request. |
| `ProxyHandler.log_message` | 47-49 | `self, format: str, *args: object` | Suppress the default per-request stderr log. |
| `ProxyHandler._json` | 51-60 | `self, status: int, payload: Mapping[str, object]` | Write one JSON response and close the connection. |
| `ProxyHandler._error` | 62-78 | `self, status: int, error: str, error_code: str, request_id: str` | Write one proxy-level error response. |
| `ProxyHandler._authorized` | 80-86 | `self` | Check the bearer token in constant time. |
| `ProxyHandler.do_GET` | 88-101 | `self` | Answer the unauthenticated health probe. |
| `ProxyHandler._read_body` | 103-138 | `self, request_id: str` | Parse the request body or write the appropriate error. |
| `ProxyHandler._audit` | 140-160 | `self, request_id: str, command: str, body: Mapping[str, object], result: Mapping[str, object]` | Record one completed call without page text or payloads. |
| `ProxyHandler.do_POST` | 162-204 | `self` | Run one allowlisted command for an authenticated caller. |
| `create_server` | 207-213 | `address: tuple[str, int], runner: BskRunner, token: str` | Create the bridge server for one runtime configuration. |

### `validation.py`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `_clean_flagless` | 24-33 | `value: object, field: str, limit: int` | Validate one value passed as its own argv element. |
| `flagless` | 36-45 | `body: Mapping[str, object], field: str, limit: int = 2048` | Return a required value that must not read as a flag. |
| `optional_flagless` | 48-57 | `body: Mapping[str, object], field: str, limit: int = 2048` | Return an optional value, refusing one that reads as a flag. |
| `sid` | 60-68 | `body: Mapping[str, object]` | Return a validated session id. |
| `optional_sid` | 71-76 | `body: Mapping[str, object]` | Return a validated session id when the body carries one. |
| `tab_id` | 79-96 | `body: Mapping[str, object]` | Return a positive 64-bit browser tab id. |
| `sess` | 99-105 | `body: Mapping[str, object], base: Sequence[str]` | Append the optional session argument to one command argv. |
| `text_arg` | 108-123 | `body: Mapping[str, object], field: str, limit: int = 2048` | Return free text that may be empty but not read as a flag. |
| `csv_arg` | 126-143 | `body: Mapping[str, object], field: str, limit: int = 512` | Return an optional comma-separated filter. |
| `with_json` | 146-151 | `args: Sequence[str], body: Mapping[str, object]` | Append --json when the caller asks for the JSON envelope. |
| `json_arg` | 154-166 | `body: Mapping[str, object], field: str` | Return one JSON payload re-serialised as a compact argument. |
| `bounded_int` | 169-182 | `body: Mapping[str, object], field: str, low: int, high: int` | Read an integer from the body and check its bounds. |
<!-- agents-index:end -->
