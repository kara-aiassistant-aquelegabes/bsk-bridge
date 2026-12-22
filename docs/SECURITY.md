# Security

## The trust boundary

The bridge is a remote control for a browser that holds live sessions to your accounts. Treat
the token as being as sensitive as the browser profile itself: whoever holds it can run every
allowlisted command.

```
caller  --(bearer token, HTTP)-->  bridge  --(spawn)-->  bsk  -->  daemon  -->  browser
```

Two walls stand between a caller and an arbitrary command:

1. **A fixed allowlist.** `ALLOWED_COMMANDS` in `bsk_bridge/commands.py` maps each permitted
   command to a builder that validates its arguments and returns an argv array. A command not in
   that mapping is answered 400 before any process exists. Arguments are never passed through a
   shell.

   There is no shell, so the remaining way a value can change the meaning of a command is to be
   parsed as an option. Three rules close it: a session id must match
   `^[A-Za-z0-9_][A-Za-z0-9_-]{0,63}$`; a value sent as its own argv element is refused when it
   starts with `-`; and a JSON payload is parsed and re-serialised before it reaches the child.
   `extract` is exposed for standard output only, because its CSV form writes a file on the host
   running the browser, which the caller cannot read.

   The same rules cover the dialog and operation commands. A dialog id, operation id and session
   id are validated before the child starts; the prompt text may be empty, and a value that reads
   as a flag is refused. `dialog accept` and `dialog dismiss` are explicit calls: the bridge never
   answers a native dialog on its own, and `operation await` retrieves the original result without
   repeating the action. New commands do not accept an output path or any option that writes on
   the browser host.

   The same rules cover `press` and `fill --no-clear`. `press` validates the key as a flagless
   positional argument (non-empty, no leading dash, no NUL, at most 64 characters); its target is
   a selector or a `@?e[0-9]+` reference, never both, and the optional observation, context,
   expectation and JSON arguments pass through the same validators. `fill` forwards `--no-clear`
   as a fixed flag with no value when the caller asks for append mode. No key, selector,
   observation or value reaches a shell.

   The same rules cover `wheel`. It requires a session id and accepts an optional target as
   a selector or a `@?e[0-9]+` reference, never both. `deltaX` and `deltaY` are finite
   numbers bounded to an absolute value of 1,000,000, accepted as numbers or numeric strings
   and passed through in their stripped text; booleans, non-finite values, empty strings and
   out-of-range values are refused, and at least one axis must be nonzero. `modifiers` takes
   only a comma-separated subset of `alt`, `ctrl`, `meta` and `shift` with no empty token.
   The optional `timeoutMs` is an integer between 1 and 60000, sent as `--timeout <ms>ms`.
   `wheel` accepts no output path and no shell. With `tabId`, the same ownership preflight
   described below runs before the wheel command.

   `tab borrow` and `tab return` validate a positive 64-bit `tabId` and a session id before the
   child starts. Borrowing a user tab is a state-changing action and the browser extension still
   asks the user to confirm. The bridge never passes `--no-confirm`, never changes Automation
   settings and never retries a borrow. The optional confirmation wait is capped at 90 seconds so
   bsk's structured timeout returns before the bridge's 120-second child timeout.

   Task-tab targeting validates a positive 64-bit `tabId` and requires a session id before the
   child starts. The local bsk CLI treats an explicit user tab as visible for passive reads, so
   the bridge enforces ownership itself: before running a targeted command it asks bsk for the
   session's agent-scoped tabs (`tab list --session <id> --scope agent --json`) and refuses with
   HTTP 403 `tab_not_owned` when the requested tab is not in that list. A user tab or a tab
   from another session therefore cannot be targeted; borrowing remains the only path to a user
   tab, with the confirmation prompt above. The check fails closed: a malformed or truncated tab
   list gets `tab_check_failed`, a preflight bsk failure is propagated, and the requested
   command does not run in either case. `tab borrow`, `tab return` and commands without `tabId`
   trigger no preflight.

2. **A client-side list.** `ALLOWED_COMMANDS` in `bsk-client.mjs` refuses the same names before
   the request leaves the calling process. It is a second wall, not a replacement for the first.

## What the token protects, and what it does not

| Protects | Does not protect |
|---|---|
| Anyone who cannot read the token | Someone who can read it |
| Requests replayed over plain HTTP on a shared link | Eavesdropping on a network you do not control |
| — | A caller that already runs as the same user on the host |

The comparison is constant time (`secrets.compare_digest`), so response timing does not leak the
shared prefix. `tests/test_auth_timing.py` pins that.

If the traffic crosses a network you do not fully trust, terminate TLS in front of the bridge
(`tailscale serve`, a reverse proxy with a certificate) rather than binding it somewhere public.

## Choosing the bind address

`BSK_PROXY_BIND` is the decision that matters most, and it defaults to the safe one.

| Value | Exposure |
|---|---|
| `127.0.0.1` | This host only |
| A private overlay address (Tailscale, WireGuard, a container host bridge) | The machines on that overlay, authenticated by it as well as by the token |
| `0.0.0.0` | Everything routeable to the host |

Nothing in this code decides the address for you. That is deliberate: a default that reached
beyond the host would be a decision made in secret on somebody's laptop.

## What the bridge runs and stores

- It spawns `bsk` with an argv array and `BSK_AUTO_START=0`. It never spawns a shell, never
  writes a credential anywhere, and never reads a cookie.
- Its `.env` holds the token and the path to `bsk`. The installer writes it at mode 600, owned by
  the service user.
- The audit log, when `BSK_LOG_FILE` is set, records one line per call: the command name, whether
  it succeeded, how long it took, a `requestId` and the error code when there is one. For dialog,
  operation and tab calls it also records the target id (`dialogId`, `operationId` or `tabId`),
  never the prompt text. Task-tab targeting audits every preflight outcome, including
  `tab_not_owned` and `tab_check_failed`, with the target id and error code. It records no
  URLs, no page text, no child output and no token.
- Child output is capped at 4 MiB for stdout and 64 KiB for stderr. A capped field is marked
  `stdoutTruncated` or `stderrTruncated` and is not interpreted as JSON.

## What an escalation costs

When a call escalates to the signed-in profile, the page is fetched with that profile's cookies:

- the site sees the account, and the visit is recorded in its history on the host
- a page that personalises its output shows the account's version, not an anonymous visitor's
- a session cookie accepted in that mode stays in the profile, which is what makes the next call
  cheaper and the trail longer

So the rule is: anonymous first, escalate only when the site refuses, and say so when it happens.
Every escalation prints one line to stderr, and `openAccount()` returns `escalated: true` with
the account name.

## What this project does not do

- No write action on behalf of an account: no posting, commenting, opening an issue or reacting.
- No credential storage, no login automation, no cookie export.
- No telemetry, no phone-home, no update check.

Adding any of those is a design change, not a feature flag.
