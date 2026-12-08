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
node bsk-client.mjs browsers
export BSK_BROWSER_INSTANCE=<INSTANCE column>
```

Done when the instance id is set. The browser name will not work: the CLI refuses
`--browser chrome` even while it prints that name. Every call that opens a page needs this id.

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

## Failure signs, and what each means

| Message | Meaning | Owner |
|---|---|---|
| `missing or invalid bearer token` | Token mismatch between host `.env` and caller | agent |
| `BSK_BRIDGE_URL is not set` | The client refuses to guess an address | agent |
| `no online browser matches the requested selector` | Instance id stale, or a browser name was used | agent |
| `The bsk daemon is not reachable` | Daemon stopped, or never started outside the sandbox | human |
| `escalation did not help` | Not signed in on the profile for that service | human |
| `account pattern does not compile` | Broken regex in `bsk-accounts.yml` | agent |
