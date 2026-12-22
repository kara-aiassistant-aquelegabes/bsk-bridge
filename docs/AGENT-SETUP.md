# Agent setup

An executable checklist for an agent configuring the bridge in its own environment. Work top to
bottom and stop at the first step that fails: each one names what "done" looks like.

Steps are tagged:

- **[agent]**: you do this, in your own environment.
- **[host]**: this must happen on the machine with the browser. You can run it if you have
  shell access there; otherwise hand it to the human.
- **[human only]**: needs a person at the desktop browser. Never pretend to have done it.

## 0. Ask before doing anything **[agent]**

Collect these four values, because every later step needs them and none can be guessed:

1. Where does the browser run: this machine, or another one? (decides the URL)
2. Is BrowserSkill already installed there, with the extension connected? (see
   [HOST-SETUP.md](HOST-SETUP.md) sections 1 and 2 if not)
3. Which third-party services need the signed-in profile? (decides `bsk-accounts.yml`)
4. What address can reach the host from here? (decides `BSK_PROXY_BIND`)

If the answer to 2 is no, stop and hand over [HOST-SETUP.md](HOST-SETUP.md) with its
**[human only]** steps marked.

## 1. Verify the bridge answers **[agent]**

```bash
curl -s "$BSK_BRIDGE_URL/health"
```

Done when it returns `{"status": "ok", ...}`. If it refuses the connection, the bridge is not
running or the address is wrong; this step does not need a token, so a 401 is not possible here.

## 2. Set the two required variables **[agent]**

```bash
export BSK_BRIDGE_URL=http://<host>:<port>
export BSK_BRIDGE_TOKEN=<token>          # or: export BSK_TOKEN_FILE=/path/to/token
```

Done when `node bsk-client.mjs status` prints a daemon version instead of a connection error.

There is deliberately no default for either variable. A wrong token produces
`missing or invalid bearer token`; a missing one produces a client-side error before any
request leaves your process.

## 3. Find the browser instance id **[agent]**

```bash
node bsk-client.mjs browsers json=1
export BSK_BROWSER_INSTANCE=<instance_id from the browsers reply>
```

Done when the instance id is set. The browser name will not work: the CLI refuses
`--browser chrome` even while it prints that name. Every call that opens a page needs this id.
`--browser` accepts an instance id or a unique label, never a browser name. With more than one
connected browser, choose the instance explicitly instead of taking the first row.

## 4. Write the accounts file **[agent]**

Copy `bsk-accounts.yml` and keep only the services you need. Each entry declares:

```yaml
services:
  <name>:
    domains: [<host>]            # suffixes; a subdomain matches its parent
    mode: escalate|linked|anon
    check:                        # required for escalate
      url: <page or endpoint that reveals the session>
      logged-out: [<markers>]     # case-insensitive, matched in title + text
      account: <regex>            # optional; first capture group is the name
```

Done when the file loads:

```bash
node -e 'import("./accounts.mjs").then(m=>console.log(m.loadRegistry("./bsk-accounts.yml")))'
```

A broken file fails at load with `file:line: reason`, never at request time.

## 5. Run one real call **[agent]**

```bash
node -e '
import("./accounts.mjs").then(async ({ loadRegistry, serviceForHost }) => {
  const { openAccount } = await import("./accounts-open.mjs");
  const registry = loadRegistry("./bsk-accounts.yml");
  const url = process.argv[1];
  const page = await openAccount(url, { registry, inspect: serviceForHost(registry, url) });
  console.log(page.mode, page.account, page.title, page.text.length);
});' "https://example.com"
```

Done when it prints `incognito null <title> <bytes>`. An `example.com` page must never escalate.
If it does, the `check.logged-out` markers of the service you added are too loose.

## 6. Verify the escalation **[agent]**

Pick one service from your file and call a URL on it. Done when the output shows
`escalated to the signed-in profile` on stderr and the returned `account` matches the account
signed in on the host.

If it says `escalation did not help`, the account is not signed in on that profile. That is a
**[human only]** fix.

## Dialog, reference and recovery flows **[agent]**

When an action answers `errorCode: dialog_pending`, do not repeat the action. Read the pending
dialog with `dialog status sessionId=<id>`, decide with `dialog accept` or `dialog dismiss`
including `dialogId`, then fetch the original result with `operation await operationId=<id>`.
The dialog ids and operation id come from the reply; `dialog accept` also takes `text=` for a
prompt. `operation cancel` cancels an outstanding operation. A second refusal carries
`dispatched: false`, which means the new action did not run.

To click or fill by the reference from the latest observation, run `sync` first and pass `ref`
such as `@e12` with `contextId` from the sync reply. A reference is tied to the document; after
navigation or a replaced page, sync again and use the new reference. `selector` and `ref` are
mutually exclusive.

`press sessionId=<id> key=<key>` sends one key, such as `Escape`, `Enter`, `Tab` or a shortcut
like `Ctrl+Alt+Left`; the key must not start with `-`. Pass `ref` or `selector` to target an
element, or omit both for an untargeted key. `noPopupTracking=1` forwards
`--no-popup-tracking`. A targeted press after `sync` carries the `contextId` from the sync
reply, like `click`; an untargeted press needs `observation` from the latest `sync` reply,
because bsk's strict observation check rejects an untargeted key without one. `fill` replaces
the target text by default: pass `noClear=1` to append at the end instead (`--no-clear`), which
controlled inputs need when a clearing fill triggers a re-render.

For a stuck automation session, inspect `session list json=1` and `tabs sessionId=<id> json=1`,
then close only the caller's scope with `close scope=<scope>`. `close --all` is not exposed. User
tabs are not closed by a session stop.

### Task-tab targeting **[agent]**

A page can open another tab while the session keeps the original. List the tabs visible to the
session with `tabs sessionId=<id> json=1` and read each entry's `tab_id` and `scope`. A task
tab the session owns has `scope: "agent"`; a user tab in a normal window has `scope: "user"`.

Pass `tabId` together with `sessionId` to target one agent-owned task tab. The bridge accepts
it on `sync`, `observe`, `navigate`, `screenshot`, `click`, `fill`, `press`, `wheel`, `read`,
`extract discover`, `extract table`, `debug start`, `debug requests`, `debug request` and
`debug stop`. The id is a positive 64-bit integer, numeric or as a decimal string. Without
`sessionId` the call is refused. Omitting `tabId` keeps the default behaviour: the command
acts on the active tab.

For example, a click on a page opens a PDF in a new agent tab Y while the original page stays
open in tab X. Read the tabs, then return to the original tab and keep working on it:

```bash
node bsk-client.mjs tabs sessionId=<id> json=1
node bsk-client.mjs observe sessionId=<id> tabId=<X>
node bsk-client.mjs click sessionId=<id> tabId=<X> selector="a.link"
```

The bridge checks ownership before running the command with `tab list --session <id> --scope
agent --json`. A `tabId` outside the session's agent tabs, including a `scope: "user"` tab or
a tab from another session, is refused with HTTP 403 and `errorCode: tab_not_owned`; the
command does not run. If the check cannot read the tab list, the reply carries
`errorCode: tab_check_failed` and the command does not run either. User tabs remain reachable
only through `tab borrow`.

### User tabs **[agent]**

A user tab lives in a normal browser window. List the tabs visible to the session with
`tabs sessionId=<id> json=1` and pick an entry whose `scope` is `user`; never guess a `tab_id`.

When no session exists yet, create one for the borrow with
`session start browser=<instance-id> scope=<scope>`; it also accepts `incognito=1` and `noFocus=1`
and always returns the JSON reply with the new session id. `open` refuses `about:blank` (any case,
including a fragment) and points back at `session start` and `tab borrow`, because `about:blank`
does not produce a usable session.

`tab borrow tabId=<id> sessionId=<id>` moves that tab into the session's Agent Window and selects
it. The browser extension asks the user to confirm; the wait defaults to 60 seconds and
`timeoutMs` changes it within 1 to 90000. The reply is JSON with the tab and window ids. Run
`sync` after the borrow before reading or clicking in the borrowed tab.

`tab return tabId=<id> sessionId=<id>` returns the tab to its origin window; `fallback: true`
means the original window had been closed. A session stop also returns borrowed tabs. Return the
tab as soon as the step that needed it ends.

Never repeat a borrow after `confirmation_timeout`, `user_denied`, `confirmation_ui_unavailable`,
`borrow_in_progress`, `borrow_conflict`, `borrow_outcome_unknown` or a bridge timeout. Inspect
`tabs` and `session list` first; `borrow_outcome_unknown` means the tab may already have moved.
`confirmation_ui_unavailable` means the user must select an ordinary http(s) page in a normal
window of the same profile before one retry. `incognito_borrow_disabled` means the session and
the tab do not share an incognito mode, and `borrow_agent_window_tab` means the chosen tab is not
a user tab. The bridge never exposes `--no-confirm` and never changes Automation settings.

`debug requests` accepts `method`, `resourceType`, `status`, `state`, `kind`, `url` (a
case-sensitive substring, not a regex), `fields`, `limit`, `budget` and `since`. `debug request`
accepts `part=metadata|request|response|headers|timing`, `maxChars`, `offset` and `pointer`.
Credential headers and secret URL parameters are redacted by BrowserSkill before retention; the
bridge does not redact a second time and does not log child output.

### Open recovery **[agent]**

`open` accepts `sessionId=<id>` and forwards `--session <id>` after its other flags. When an `open`
without `sessionId` fails with `observation document identity changed or could not be verified;
observe again`, the bridge snapshots `session list` before the call, looks for exactly one new
session afterwards and runs one `cooperate sync` on it. A candidate must match the requested
`browser` instance when one is given. If the sync succeeds, the reply is the sync result with
`ok: true` plus `sessionId`, `recovered: true` and `warning`, and `durationMs` covers both calls.
If the sync fails, the reply keeps the original failure fields and adds `sessionId`,
`recovered: false` and `warning`, plus `sessionCreated: true` when the session id came from the
new-session detection. Ambiguous new sessions, a browser mismatch, an unreadable snapshot or a
failed second listing return the original failure unchanged and run no sync. With an explicit
`sessionId` the bridge skips the session list and recovers on that session. The bridge never
repeats `open` and never retries navigation.

### Session idle timeout and keepalive **[agent]**

The bsk daemon closes a session after five minutes idle by default, and reaping the session
also closes its Agent Window. A later call on that id fails with `session not registered or
already stopped`, and `session list json=1` no longer shows it. Both signs can mean the
session expired from idle time, was stopped explicitly, or had its Agent Window closed.

The bridge cannot change the host daemon flags (`--session-idle`, `BSK_SESSION_IDLE`), so
treat the timeout as a host setting (see [HOST-SETUP.md](HOST-SETUP.md) section 2). bsk does
not expose the remaining idle time, so plan the gap yourself.

For a passive gap shorter than the timeout, refresh the session with an existing cheap read:

```bash
node bsk-client.mjs tabs sessionId=<id> json=1
```

bsk touches session activity on every tool call, so this call refreshes the idle deadline. It
runs `tab list --session` and does not change the page, the context or the latest observation.
Repeat it comfortably before the timeout expires. A gap longer than a short poll can cover
needs a larger `--session-idle` configured on the host.

After an idle expiry, start a new session and sign in again when the service requires it.

### Tables and virtualized grids **[agent]**

`extract table` reads only the rows loaded in the DOM at that moment. A virtualized grid
keeps a window of rows in the DOM and replaces them as it scrolls, so one call can return
fewer rows than the dataset has. Read the coverage block before trusting the result:
`coverage.dataset_complete` is the completeness field and reports `unknown` or
`incomplete`; `coverage.truncated` is true only when a collection budget stopped the read,
so `truncated: false` does not mean the table is complete. Compare `rows_returned` with
`declared_rows` and read the `warnings` list, such as `partial_dom_dataset`.

When the dataset is incomplete, check what the page actually renders before scrolling:
`extract discover` lists the document tree and is the way to find a table inside a shadow
root or an iframe. Then loop:

1. Run `sync` or `observe` on the session and note the `contextId` from the reply.
2. Run `wheel` in bounded steps against the grid container selector, or use `ref` from the
   latest observation instead of `selector`:

   ```bash
   node bsk-client.mjs wheel sessionId=<id> selector='[role="grid"]' deltaY=600 contextId=<ctx>
   ```

   `wheel` requires `sessionId`. `deltaX` and `deltaY` are finite numbers with an absolute
   value up to 1,000,000 and at least one axis must be nonzero. `modifiers` accepts a
   comma-separated subset of `alt,ctrl,meta,shift`, and `timeoutMs` is 1 to 60000. An
   untargeted wheel needs `observation` from the latest `sync` reply, like an untargeted
   `press`. With `tabId`, the same task-tab ownership preflight as the other targeted
   commands runs before the wheel.
3. Run `extract table` again with a bounded `maxRows` and merge the new rows, tracking the
   highest row seen so a repeated window is not counted twice. Stop when `rows_returned`
   reaches `declared_rows` when present, when a step adds no new rows, or when the cap is
   reached. `coverage.dataset_complete` only ever reports `unknown` or `incomplete`, so it
   never becomes a complete value; verify completeness against the declared count.
4. Report `rows_returned` against `declared_rows` and the warnings when the loop stops
   early. Do not present a partial grid as complete.

`press key=End` is not a substitute for the wheel: a grid container is usually not focusable
and `press` on it fails with `cdp_failed: Element is not focusable`. Target a focusable
child or use `wheel` on the container.

## 7. Report back **[agent]**

Tell the user, in this shape:

- bridge: reachable at `<url>`, daemon version `<version>`
- browser: instance `<id>`, `<browser> <version>`, extension `<version>`
- accounts: which services are `escalate`, which are `linked`, which are `anon`
- escalated successfully: `<service>` as `<account>`
- still theirs: the list below

## What only the human can do

Hand this over verbatim; an agent that claims otherwise is lying to you.

1. **Install the browser extension** and sign in to the services the work needs.
2. **Start the daemon** with `bsk daemon start` in a terminal that stays open. It cannot be
   started from inside a job object or sandbox (`os error 5`, "does not allow breakaway").
3. **Approve the listen address.** Binding beyond `127.0.0.1` widens who can drive the browser.
4. **Keep the token secret.** Anyone holding it can run every allowlisted command.
5. **Decide a user-tab borrow prompt.** The browser asks the person to confirm; the bridge does
   not bypass that confirmation.

## Failure signs, and what each means

| Message | Meaning | Owner |
|---|---|---|
| `missing or invalid bearer token` | Token mismatch between host `.env` and caller | agent |
| `BSK_BRIDGE_URL is not set` | The client refuses to guess an address | agent |
| `no online browser matches the requested selector` | Instance id stale, or a browser name was used | agent |
| `The bsk daemon is not reachable` | Daemon stopped, or never started outside the sandbox | human |
| `escalation did not help` | Not signed in on the profile for that service | human |
| `account pattern does not compile` | Broken regex in `bsk-accounts.yml` | agent |
| `dialog_pending` | A native dialog is waiting for an explicit decision | agent |
| `ref` rejected after navigation | The reference belongs to a replaced document | agent (sync and observe again) |
| `confirmation_timeout`, `user_denied`, `borrow_outcome_unknown` | User did not confirm, declined, or the borrow result is uncertain | agent (inspect `tabs` and `session list`; never repeat blindly) |
| `confirmation_ui_unavailable` | No eligible user window page is selected | human (select an ordinary http(s) page in a normal window, then retry once) |
| `incognito_borrow_disabled` | Session and tab use different incognito modes | agent (use a matching session) |
| `borrow_in_progress`, `borrow_conflict` | Another borrow is pending or the tab conflicts | agent (inspect tabs; do not repeat) |
| `tab_not_owned` | The tab is not in the session's agent scope | agent (list tabs; use `tab borrow` for a user tab) |
| `tab_check_failed` | The ownership preflight could not read the tab list | agent (inspect `tabs` and the daemon, then retry once) |
| `session not registered or already stopped` | Session expired from idle time, was stopped, or its Agent Window closed | agent (inspect `session list` and daemon logs; start a new session or raise the host `--session-idle`) |
| `about:blank` refused by `open` | `open` cannot bootstrap a session | agent (run `session start` with `browser` and `scope`, then `tab borrow`) |
| `observation document identity changed or could not be verified; observe again` | `open` created the session but its observation failed | agent (read `sessionId`, `recovered` and `warning`; do not repeat `open` blindly) |
| `unknown command` from the bridge | The host proxy predates the command | host (upgrade and reinstall) |
