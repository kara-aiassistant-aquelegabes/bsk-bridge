# bsk-bridge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish a host-side HTTP bridge for the BrowserSkill CLI together with a client and a declarative account adapter, documented so an agent can install it and a human knows which steps are theirs.

**Architecture:** A Python 3 stdlib proxy runs on the host that owns the browser, exposing an allowlisted set of `bsk` commands over authenticated HTTP. A small ES module client on the calling side wraps that endpoint and adds `openAccount()`, which reads `bsk-accounts.yml` to decide between an anonymous session and the signed-in profile per service.

**Tech Stack:** Python 3.12 standard library only (host side), Node 22+ ES modules (calling side), YAML for the service registry, shell for the service installer.

**Spec:** `docs/superpowers/specs/2026-12-08-bsk-bridge-design.md`

## Global Constraints

- Host side: Python 3 standard library only. No third-party import.
- Calling side: Node 22 or newer, ES modules, no runtime dependency.
- The repository ships **no** IP address, Windows path, token, account name or hostname. Every environment-specific value comes from a file or an environment variable.
- The browser selector is the **instance id** printed by `bsk browsers`, never the browser name.
- Every `open` takes a fresh scope and closes its own session in a `finally`.
- A session-check result of `logged-out` **or** `blocked` escalates to the signed-in profile.
- YAML validation failures name the offending line.
- Every documentation step carries one of three tags: **host**, **agent environment**, **human only**.

## Review Focus

1. A YAML edit with a broken regex or an unknown mode must fail at load with the line number, not at request time.
2. An `open` that succeeds but returns an empty body must exit non-zero, so a shell chain stops instead of carrying an empty page.
3. A token compared by the proxy must be constant-time and rejected before any `bsk` process is spawned.
4. The account extractor must not return a subreddit ref (`t5_...`) or another field that merely looks like a name.
5. A `chrome.mjs`-style escalation must never leave an orphaned incognito session behind when the second `open` fails.

---

### Task 1: Proxy skeleton with constant-time auth and health

**Files:**
- Create: `bsk-pyproxy.py`
- Create: `tests/test_proxy.py`

**Interfaces:**
- Produces: `POST /` accepting `{"command": str, ...}` with `Authorization: Bearer <token>`, returning `{"ok": bool, "stdout": str, "stderr": str, "error": str?, "code": int?, "durationMs": int}`; `GET /health` returning `{"status": "ok", "bsk": str, "port": int}`; `/health` with no version field so the file stays reusable.

- [ ] **Step 1: Write the failing test**

```python
def test_health_answers_without_auth():
    with serve({"BSK_PROXY_TOKEN": "x" * 24}) as base:
        body = get_json(f"{base}/health")
        assert body["status"] == "ok"

def test_post_without_token_is_rejected_before_running_bsk():
    with serve({"BSK_PROXY_TOKEN": "x" * 24}) as base:
        code, body = post_json(base, {"command": "status"}, token=None)
        assert code == 401
        assert fake_bsk.was_invoked() is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/test_proxy.py -v`
Expected: FAIL, `ModuleNotFoundError` or connection refused.

- [ ] **Step 3: Implement the server and auth**

`bsk-pyproxy.py` reads its configuration with `cfg(name, default)` where the process
environment wins over a `.env` file beside the script. Token validated with
`secrets.compare_digest`. `Handler.close_connection = True` and an explicit
`Connection: close` header on every response, because keep-alive desynchronises the
parser when a body exceeds the read window. Requests are rejected with 401 before any
subprocess is created.

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest tests/test_proxy.py -v`
Expected: PASS, 2 passed.

- [ ] **Step 5: Commit**

```bash
git add bsk-pyproxy.py tests/test_proxy.py
git commit -m "feat: proxy skeleton with constant-time bearer auth"
```

### Task 2: Command allowlist with per-command argument builders

**Files:**
- Modify: `bsk-pyproxy.py`
- Create: `tests/test_allowlist.py`

**Interfaces:**
- Produces: `ALLOWED_COMMANDS: dict[str, Callable[[dict], list[str]]]`; an unknown command returns HTTP 400 with `{"error": "unknown command: <name>"}` and exits before spawning.

- [ ] **Step 1: Write the failing test**

```python
def test_unknown_command_is_refused():
    code, body = call("rm -rf /")
    assert code == 400 and "unknown command" in body["error"]

def test_open_requires_url():
    code, body = call("open", noFocus=1)
    assert code == 400 and body["error"] == "'url' is required"

def test_open_builds_the_expected_argv():
    argv = build("open", {"url": "https://example.com", "noFocus": 1, "scope": "s1", "browser": "abc"})
    assert argv == ["--scope", "s1", "open", "https://example.com", "--no-focus", "--browser", "abc"]

def test_navigate_passes_context_and_observation():
    argv = build("navigate", {"url": "u", "context": "c", "observation": "o"})
    assert argv == ["navigate", "u", "--context", "c", "--observation", "o"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/test_allowlist.py -v`
Expected: FAIL, `ALLOWED_COMMANDS` not defined.

- [ ] **Step 3: Implement the allowlist**

Builders are small pure functions taking the request body and returning `argv`.
Commands: `doctor`, `status`, `version`, `browsers`, `logs`, `tabs`, `session start`,
`session stop`, `session list`, `open`, `navigate`, `observe`, `screenshot`, `sync`,
`close`, `close session`, `click`, `fill`. `EXEC_TIMEOUT` caps a call; `MAX_CONCURRENT`
caps parallelism; the audit log writes one JSON line per call and per outcome.

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest tests/test_allowlist.py -v`
Expected: PASS, 4 passed.

- [ ] **Step 5: Commit**

```bash
git add bsk-pyproxy.py tests/test_allowlist.py
git commit -m "feat: fixed command allowlist with per-command argv builders"
```

### Task 3: Daemon-not-running diagnosis

**Files:**
- Modify: `bsk-pyproxy.py`
- Modify: `tests/test_allowlist.py`

**Interfaces:**
- Produces: a `hint` field on the failure payload when `bsk` stderr contains `does not allow breakaway`, `os error 5` or `Acesso negado`.

- [ ] **Step 1: Write the failing test**

```python
def test_breakaway_error_carries_a_hint():
    result = run_bsk_with_stderr("cannot start an independent Windows daemon; os error 5")
    assert "start it on the host" in result["hint"].lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/test_allowlist.py::test_breakaway_error_carries_a_hint -v`
Expected: FAIL, `KeyError: 'hint'`.

- [ ] **Step 3: Implement the hint**

`run_bsk()` exports `BSK_AUTO_START=0` into every child, so a client never tries to
detach a daemon it is not allowed to create, and attaches the hint to the failure.

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest tests/test_allowlist.py -v`
Expected: PASS, 5 passed.

- [ ] **Step 5: Commit**

```bash
git add bsk-pyproxy.py tests/test_allowlist.py
git commit -m "feat: diagnose a daemon that cannot be started from the client side"
```

### Task 4: Client with `exec()` and a fake-bridge test

**Files:**
- Create: `bsk-client.mjs`
- Create: `tests/client.test.mjs`
- Create: `package.json`

**Interfaces:**
- Produces: `export async function exec(command, extra = {})` returning the parsed JSON reply and throwing `Error` on `ok: false`; `export const ALLOWED_COMMANDS`; the token read from `BSK_BRIDGE_TOKEN` or a file named by `BSK_TOKEN_FILE`.

- [ ] **Step 1: Write the failing test**

```javascript
test('exec sends the bearer token and returns the parsed body', async () => {
  const out = await exec('status');
  assert.equal(out.ok, true);
});

test('a refused command throws with the proxy message', async () => {
  await assert.rejects(() => exec('rm -rf /'), /unknown command/);
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test tests/client.test.mjs`
Expected: FAIL, cannot find module `bsk-client.mjs`.

- [ ] **Step 3: Implement the client**

`exec` posts JSON to `BSK_BRIDGE_URL` (no default value, because a default address
is an environment leak) and throws the proxy's `error` text on failure. CLI entry is
detected with `pathToFileURL(resolve(process.argv[1])).href === import.meta.url`, not
`require.main`, because the file is an ES module.

- [ ] **Step 4: Run test to verify it passes**

Run: `node --test tests/client.test.mjs`
Expected: PASS, 2 passed.

- [ ] **Step 5: Commit**

```bash
git add bsk-client.mjs tests/client.test.mjs package.json
git commit -m "feat: bridge client with explicit bridge url and token file"
```

### Task 5: Account registry loader with line-numbered validation

**Files:**
- Create: `accounts.mjs`
- Create: `bsk-accounts.yml`
- Create: `tests/accounts.test.mjs`

**Interfaces:**
- Produces: `export function loadRegistry(path)` returning `{ services: Map<string, Service> }` where `Service = { name, domains, mode: 'escalate'|'linked'|'anon', check?: { url, loggedOut: string[], account?: RegExp } }`; throws `Error` with `"<file>:<line>: <reason>"` on any invalid entry.

- [ ] **Step 1: Write the failing test**

```javascript
test('a service with an unknown mode fails naming the line', () => {
  assert.throws(() => loadRegistry(fixture('bad-mode.yml')), /bad-mode\.yml:4: unknown mode "sometimes"/);
});

test('a regex that does not compile fails naming the line', () => {
  assert.throws(() => loadRegistry(fixture('bad-regex.yml')), /account pattern does not compile/);
});

test('a duplicated service fails', () => {
  assert.throws(() => loadRegistry(fixture('dup.yml')), /duplicate service/);
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test tests/accounts.test.mjs`
Expected: FAIL, cannot find module `accounts.mjs`.

- [ ] **Step 3: Implement the loader**

A minimal YAML subset parser is not acceptable: use a small hand-written indentation
parser only if it can report line numbers, otherwise emit YAML errors with the parser's
own line information. Each `Service` is frozen after validation.

- [ ] **Step 4: Run test to verify it passes**

Run: `node --test tests/accounts.test.mjs`
Expected: PASS, 3 passed.

- [ ] **Step 5: Commit**

```bash
git add accounts.mjs bsk-accounts.yml tests/accounts.test.mjs
git commit -m "feat: declarative account registry with line-numbered validation"
```

### Task 6: `openAccount()` with session check and escalation

**Files:**
- Create: `accounts-open.mjs`
- Modify: `bsk-client.mjs`
- Create: `tests/openaccount.test.mjs`

**Interfaces:**
- Consumes: `exec()` from Task 4, `loadRegistry()` from Task 5.
- Produces: `export async function openAccount(url, opts)` returning `{ title, text, links, mode: 'incognito'|'signed-in', escalated: boolean, account: string|null, sessionId: string }`.

- [ ] **Step 1: Write the failing test**

```javascript
test('a blocked check escalates to the signed-in profile', async () => {
  const page = await openAccount('https://www.reddit.com/r/selfhosted/');
  assert.equal(page.escalated, true);
  assert.equal(page.mode, 'signed-in');
});

test('a service marked linked skips the anonymous attempt', async () => {
  const page = await openAccount('https://github.com/settings/profile');
  assert.equal(page.mode, 'signed-in');
});

test('an unblocked page stays anonymous', async () => {
  const page = await openAccount('https://example.com');
  assert.equal(page.mode, 'incognito');
});

test('a failed escalation closes the first session', async () => {
  await assert.rejects(() => openAccount('https://example.com', { _failSecond: true }));
  assert.equal(fakeSessions.open, 0);
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `node --test tests/openaccount.test.mjs`
Expected: FAIL, cannot find module `accounts-open.mjs`.

- [ ] **Step 3: Implement the flow**

Resolve the service by domain suffix, then `mode`: `linked` goes straight to the
profile, `anon` never escalates, `escalate` runs the check and escalates on
`logged-out` **or** `blocked`. Escalation prints one line to stderr. Both sessions are
closed in `finally`.

- [ ] **Step 4: Run test to verify it passes**

Run: `node --test tests/openaccount.test.mjs`
Expected: PASS, 4 passed.

- [ ] **Step 5: Commit**

```bash
git add accounts-open.mjs bsk-client.mjs tests/openaccount.test.mjs
git commit -m "feat: openAccount with session check and announced escalation"
```

### Task 7: Host installer script

**Files:**
- Create: `install-host-service.sh`
- Create: `bsk-bridge.service`
- Create: `docs/HOST-SETUP.md`

**Interfaces:**
- Produces: an installed systemd unit named `bsk-bridge.service` running the proxy as an unprivileged user, enabled at boot.

- [ ] **Step 1: Write the failing test**

```bash
#!/usr/bin/env bash
# refuses to install without a token
set -euo pipefail
out=$(BSK_PROXY_TOKEN= ./install-host-service.sh --dry-run 2>&1 || true)
grep -q 'BSK_PROXY_TOKEN is required' <<<"$out"
grep -q 'start it on the host' <<<"$out"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `bash tests/install.test.sh`
Expected: FAIL, script not found.

- [ ] **Step 3: Implement the installer**

`set -euo pipefail`, normalise CRLF from the start with `sed -i 's/\r$//'` on the
copied files before executing them, refuse to start without a token of at least 16
characters, `chown` the directory to the service user, `.env` at mode 600, then
`systemctl enable --now` and a `/health` probe that fails the install if the probe
does not answer.

- [ ] **Step 4: Run test to verify it passes**

Run: `bash tests/install.test.sh`
Expected: PASS on both greps.

- [ ] **Step 5: Commit**

```bash
git add install-host-service.sh bsk-bridge.service docs/HOST-SETUP.md tests/install.test.sh
git commit -m "feat: host installer with CRLF normalisation and health probe"
```

### Task 8: Documentation for the three audiences

**Files:**
- Create: `README.md`
- Create: `LICENSE`
- Create: `docs/HOST-SETUP.md`
- Create: `docs/AGENT-SETUP.md`
- Create: `docs/ACCOUNTS.md`

**Interfaces:**
- Consumes: the behaviour of every earlier task; nothing is described here that a task does not already implement.

- [ ] **Step 1: Write the failing check**

```bash
# every step must be tagged, and no environment value may appear
! grep -rEn '([0-9]{1,3}\.){3}[0-9]{1,3}|/mnt/[a-z]/|bsk_[A-Za-z0-9]{16,}' README.md docs/
grep -c 'host\*\*\|agent environment\*\*\|human only\*\*' docs/HOST-SETUP.md docs/AGENT-SETUP.md
```

- [ ] **Step 2: Run it to verify it fails**

Run: `bash tests/docs.test.sh`
Expected: FAIL, files missing.

- [ ] **Step 3: Write the documentation**

`README.md` states in three lines what this is, the dependency on BrowserSkill with the
MIT notice, and the quick start. `HOST-SETUP.md` covers installing BrowserSkill and the
extension, starting the daemon where it outlives client calls, finding the binary path
and the instance id, and running the proxy. `AGENT-SETUP.md` is an executable checklist
for an installing agent, ending with the list of steps that are **human only**.
`ACCOUNTS.md` documents the registry schema, how to add a service, how to write a
check, and the three measured traps: the GitHub 401 on `api.github.com/user`, the
Reddit `t5_` name, and the scope rule.

- [ ] **Step 4: Run the check to verify it passes**

Run: `bash tests/docs.test.sh`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add README.md LICENSE docs tests/docs.test.sh
git commit -m "docs: host, agent and account setup with tagged steps"
```

## Self-review notes

- Spec coverage: every goal maps to a task; the documentation requirement maps to Task 8 and Task 7.
- The plan leaves the YAML parser choice to the builder, because the test pins the observable behaviour (line numbers in the message) rather than the implementation.
- Task 6's `_failSecond` hook exists only in the test double, never in the shipped client.
