# bsk-bridge

<!-- agents-index:begin -->
## Index

### `accounts-open.mjs`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `sessionIdOf` | 18-20 | `stdout = ""` | The open reply starts with `[state session=<id> tab=<id> ...]`. |
| `parse` | 23-79 | `body` | Split the accessibility dump into a title, readable text and links. |
| `parse.clean` | 43-50 | `s` | Chrome repeats each sentence as a paragraph and again per inline run, and indents inside the string. |
| `normaliseCheck` | 89-97 | `check` | Normalise a check block so the caller never has to know which field style it came in. |
| `classifyCheck` | 105-124 | `capture, check` | Classify a capture against the service check. |
| `bskBrowser` | 127-135 | none | Return the configured browser instance id. |
| `closeQuietly` | 138-145 | `sessionId` | Close a session without hiding the page content on failure. |
| `readOnce` | 148-171 | `url, { scope, linked, failOnSecond } = {}` | One `open`, one fresh scope, one closed session. |
| `openAccount` | 185-221 | `url, opts` | Read a URL as the account the registry says is needed, or anonymously. |
| `classifyFor` | 224-228 | `service, scope, linked` | Read the check page and classify it for one service. |
| `probeAccount` | 231-235 | `service, scope` | Return the account name shown by the check page, when present. |
| `finish` | 238-248 | `page, { escalated, account }` | Shape the final page result for the caller. |

### `accounts.mjs`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `stripComment` | 28-41 | `line` | Strip a trailing comment that is not inside quotes. |
| `parseScalar` | 44-69 | `raw, file, lineNo` | Parse one scalar or inline list value from the registry. |
| `parseYaml` | 76-112 | `text, file` | Parse the YAML subset the registry needs: nested maps, inline lists and scalars. |
| `nodeAt` | 115-122 | `parsed, path` | Follow a path of map keys and return its node, or null. |
| `loadRegistry` | 130-217 | `path` | Load and validate the registry. |
| `loadRegistry.at` | 145-148 | `key` | Return the source line for one key in this service node. |
| `serviceForHost` | 220-238 | `registry, url` | Find the service whose domain suffix matches the URL host, longest first. |

### `bsk-client.mjs`

| Function | Lines | Parameters | Description |
| --- | --- | --- | --- |
| `bridgeUrl` | 59-65 | none | Return the configured bridge URL without a trailing slash. |
| `token` | 68-78 | none | Return the bearer token from the environment or the token file. |
| `exec` | 88-107 | `command, extra = {}` | Send one allowlisted command to the bridge. |
| `bskError` | 115-134 | `reply` | Read the structured error bsk emits when a command was called with --json. |
| `failure` | 143-165 | `reply` | Normalise a failed reply into the fields a caller decides on. |
| `health` | 168-171 | none | GET /health: reachability without spending a bsk call. |
<!-- agents-index:end -->

<!-- folder-indexes:begin -->
## Folder indexes

- [bsk_bridge/AGENTS.md](bsk_bridge/AGENTS.md)
- [tests/AGENTS.md](tests/AGENTS.md)
<!-- folder-indexes:end -->
