# bsk-bridge: design

Date: 2026-12-08
Status: approved by Gabriel Santos on 2026-12-08

## Intent

Expose the BrowserSkill CLI (`bsk`) over HTTP to another process that cannot reach
the daemon, and let that process pick between an anonymous browser session and the
signed-in profile, per third-party service.

The bridge is not needed to use `bsk`. It exists for the case measured here: the
agent runs in a container, the daemon runs on the Windows host, and no route
carries a Windows named pipe. The proxy turns the pipe into an authenticated HTTP
endpoint with a fixed command allowlist.

## Goals

- One HTTP endpoint with a hard allowlist of `bsk` commands and per-command
  argument validation.
- A client library, small enough to read in one sitting, with a single method
  that answers "read this URL as this account".
- A declarative service registry: adding a service means editing one YAML file,
  never writing code.
- Documentation that tells an installing agent exactly what belongs to the host
  and what belongs to its own environment, and tells the human which steps only
  they can do.
- Publishable as-is: no IP address, no Windows path, no token, no account name.

## Non-goals

- Logging in, storing credentials, or capturing cookies. The browser extension
  owns the session; the bridge only drives tabs.
- Writing actions on behalf of an account (posting, commenting, opening issues).
  Adding one is a separate request with its own risk analysis.
- Bundling or vendoring BrowserSkill.
- Replacing `bsk` for a caller that can already reach the daemon.

## Anti-goals

- Shipping any environment-specific value in the repository. A commit containing
  an IP or a token means the design failed.
- Making a host-specific default look like a universal one.

## Constraints

- Python 3 standard library only on the host side. Measured: the host here has no
  Node runtime, so a Node proxy cannot run where the daemon needs it.
- The proxy must work where `ProtectHome`/`ProtectSystem` would block the path to
  the `bsk` binary; on a Linux host that means the binary lives outside the
  sandboxed roots.
- The browser selector is the **instance id** printed by `bsk browsers`, never the
  browser name. Measured 2026-12-08: `--browser chrome` and `--browser Chrome` are
  both refused with "requested browser is not connected" while the list prints
  `chrome 158.0.0.0`.
- An incognito session and a normal session cannot share a scope, and a scope
  bound to incognito refuses a second `open` without a fresh observation. Every
  call takes its own scope and closes it.

## Approaches considered

1. **Declarative YAML registry read by the client.** Each service declares its
   domains, its mode, a session-check endpoint, expected logged-out markers and an
   account extractor. *(Chosen.)*
2. **Per-service JavaScript plugin.** More expressive, but adding a service
   becomes writing and loading code, which widens the execution surface for a job
   that is entirely declarative.
3. **No configuration, infer the service from the domain.** Zero maintenance, but
   no way to declare "GitHub requires the signed-in profile" or to add a service
   that is not baked in.

Approach 1 was chosen because it is the only one where adding a service needs no
new code.

## What was measured, and what it changed

| Service | Anonymous | Signed-in | Account extract |
|---|---|---|---|
| Reddit | `You've been blocked by network security` | JSON with `"kind": "t2"` and the account name | second `"name"` in the JSON |
| Google | `Fazer login nas Contas do Google`, redirect to `/v3/signin/identifier` | `myaccount.google.com`, title `Conta do Google` | final URL + title |
| GitHub | `Sign in to GitHub` | `## <Name> (<login>) settings` | regex over the page text |

Two findings shaped the design:

- `api.github.com/user` answers **401 even through the signed-in profile**, because
  it authenticates with an `Authorization` header, not a cookie. The check moved to
  `github.com/settings/profile`, which answers from the cookie.
- Reddit's `/api/me.json` returns a bot block anonymously, not a login prompt, so a
  check that only treats "not logged in" as a failure would never escalate. A
  blocked result escalates too, by decision of the user on 2026-12-08.

## How it is built

Three files carry the behaviour:

```
bsk-pyproxy.py    host side: allowlist per command, bearer auth, audit log, /health
bsk-client.mjs    calling side: exec() plus openAccount()
bsk-accounts.yml  services, modes, checks, extractors
```

`openAccount(url, account, options)` resolves the service from the domain, picks
the mode, tests the session against the declared endpoint, escalates when the test
reports `logged-out` or `blocked`, and returns the page with `mode`, `escalated`
and `account`. An explicit `--linked` skips the anonymous attempt.

The YAML is validated on load: a missing field, a regex that does not compile or a
duplicated service fails early with the offending line named.

```yaml
services:
  reddit:
    domains: [reddit.com, www.reddit.com]
    mode: escalate
    check:
      url: https://www.reddit.com/api/me.json
      logged-out: ["blocked by network security", "prove your humanity"]
      account: '/"kind"\s*:\s*"t2".*?"name"\s*:\s*"([^"]+)"/s'
```

## Documentation the install needs

Two audiences, and the split is the point of the request:

- **`docs/HOST-SETUP.md`**: what lives on the machine that runs the browser.
  Windows or Linux, installing BrowserSkill and its extension, starting the
  daemon in a context that outlives client calls, the `bsk` binary path, the
  browser instance id, running the proxy as a service, and the bind address the
  calling side will reach.
- **`docs/AGENT-SETUP.md`**: what an agent does in its own environment, with a
  checklist it can execute and verify: write the env file, install the client,
  create the accounts file, run the self-test, report to the user the steps only a
  human can do.
- **`docs/ACCOUNTS.md`**: the registry schema, how to add a service, how to write a
  session check, and the mistakes already measured (the GitHub 401, the Reddit
  `t5_` name, the scope rule).

Every step is marked as **host**, **agent environment** or **human only**, so an
installing agent can say "these three need you" instead of guessing.

## Left to the builder

- Repository name and final layout under the account, and the release notes for
  `v1.0.0`.
- Whether a mock `bsk` binary ships in `tests/` for an install-free self-test. The
  design says the test must be able to run without a real browser; how far that
  goes is a builder call.
- The exact wording of the dependency notice for BrowserSkill in `README.md`.
