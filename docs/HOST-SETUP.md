# Host setup

Everything on this page happens on the machine that runs the browser. An agent cannot do most
of it: the browser, the extension and the login sessions live on a desktop that belongs to a
person.

Every section is tagged:

- **[host]**: an action on the machine with the browser.
- **[human only]**: needs a person at that desktop. An agent cannot click through an extension
  installer, type a password or approve an OAuth consent screen.

The calling side is in [AGENT-SETUP.md](AGENT-SETUP.md).

## 1. Install BrowserSkill and its extension **[host, human only]**

1. Install the BrowserSkill CLI so that `bsk` is on the PATH, or note its absolute path.
2. Install the BrowserSkill browser extension in the browser you intend to automate.
3. Confirm the CLI sees the extension:

```bash
bsk --version
bsk browsers        # must list one line per connected browser
```

The `INSTANCE` column of `bsk browsers` is the id the bridge needs. The browser **name** does
not work: `bsk open --browser chrome` is refused with `requested browser is not connected`
while the list prints `chrome`. Use the instance id everywhere.

Note the id changes when the browser is reinstalled or its profile is reset.

Structured reads and extraction, target-policy cooperation, native-dialog decisions and
suspended-operation retrieval require BrowserSkill protocol 2.0 or newer; so do user-tab borrow
and return, exposed from bridge v1.2.0. Check the pair with `bsk doctor --json`: a protocol skew
in the same major is reported as still usable, while an incompatible peer is rejected before
dispatch. The bridge exposes `doctor json=1`, `status json=1` and `browsers json=1` so a caller
can read the same fields.

## 2. Start the daemon where it outlives client calls **[human only]**

The daemon must start outside the job object or service sandbox that a client call runs in.
Started from inside one, it fails with `the Job Object of this process does not allow
breakaway ... os error 5`, and no client can fix that for you.

On Windows, from a normal terminal on the desktop:

```powershell
bsk daemon start
bsk status --json     # expect a pid, a protocol version and one browser entry
```

On Linux or macOS, start it in a session that persists, for example a `systemd --user` unit or
a `tmux` session, and confirm with `bsk status`.

The bridge always runs its clients with `BSK_AUTO_START=0`. It never tries to spawn a daemon it
is not allowed to detach, and when the daemon is down it answers with a hint saying exactly
this.

### Session and daemon idle time **[human only]**

The daemon closes an idle session after `5m` by default, and reaping a session also closes
its Agent Window. The next call for that session then fails with `session not registered or
already stopped`. Two flags control this, each with an environment variable:

| Flag | Variable | Default | Meaning |
|---|---|---|---|
| `--session-idle <DURATION>` | `BSK_SESSION_IDLE` | `5m` | Idle time before the daemon closes a session |
| `--daemon-idle <DURATION>` | `BSK_DAEMON_IDLE` | `10m` | Idle time before the daemon exits; `never` keeps it running |

A supervised local daemon should run with `--daemon-idle never`, and a workflow that waits
longer than five minutes between browser calls needs a larger `--session-idle`:

```powershell
bsk daemon start --session-idle 30m --daemon-idle never
```

The values apply when the daemon starts. Changing either on a running daemon needs
`bsk daemon restart`, or stopping and restarting the foreground terminal that runs it.

The bridge does not spawn or configure the daemon, so this is a host setting. It cannot read
the remaining idle time or change the timeout on its own.

## 3. Choose the listen address **[host, human only]**

`BSK_PROXY_BIND` decides who can reach the bridge, and it is the most important security
decision on this page.

| Value | Who reaches it | Use when |
|---|---|---|
| `127.0.0.1` (default) | Only the host itself | The calling side runs on the same machine |
| An address on a private overlay network (`tailscale0`, WireGuard, the podman host bridge) | The machines on that overlay | A container or another machine calls the bridge |
| `0.0.0.0` | Everything the host can see | Never on a machine with a routable address |

If the caller is a container on the same machine, prefer the address of the private overlay the
container already uses. A container cannot reach the host's own LAN address on many setups
(hairpin NAT drops it in 1-2 ms), so a bridge bound to the LAN address looks up and answers
nothing. Measure before choosing: ask the calling side to open a TCP connection to the address
you picked.

## 4. Install the bridge as a service **[host]**

Two ways, and both are supported. Fill a `.env` and run the installer with no arguments, or
pass everything on the command line.

**From a filled `.env`** (what most people want):

```bash
cp .env.example .env
chmod 600 .env
$EDITOR .env                       # set BSK_PROXY_TOKEN, BSK_PROXY_BSK, BSK_PROXY_BROWSER

sudo ./install-host-service.sh --dry-run
sudo ./install-host-service.sh
```

The installer reads `.env` from its own directory, or from `BSK_ENV_FILE` if you point it
somewhere else. A value already exported in the shell wins over the file, matching the proxy.

**From the command line:**

```bash
sudo BSK_PROXY_TOKEN=$(openssl rand -hex 32) \
     BSK_PROXY_BSK=/full/path/to/bsk \
     BSK_PROXY_BIND=127.0.0.1 \
     ./install-host-service.sh
```

The installer:

- refuses to run without a token of at least 16 characters and an executable `bsk` path
- creates a system user `bsk-bridge` (override with `BSK_SERVICE_USER`)
- writes `/opt/bsk-bridge/.env` at mode 600 (override the directory with `BSK_INSTALL_DIR`)
- copies `bsk-pyproxy.py`, the `bsk_bridge/` package and `config.json`
- installs and starts `bsk-bridge.service`, then polls `/health` and fails if it never answers

The repository ships `.env.example` with every setting the proxy reads, each one commented and
empty except the two safe defaults (`127.0.0.1` and `5280`). The installer writes
`$INSTALL_DIR/.env` itself, carrying over every key you had in your own `.env`, including ones it
does not handle directly. It does not blank a setting just because the script never reads it.

`BSK_PROXY_BROWSER` in that file is the **instance id**, never the browser name. Leaving it empty
makes every `open` fail with `requested browser is not connected`, because the proxy then passes
no selector at all and `bsk` refuses the default it would guess.

Check it afterwards:

```bash
systemctl status bsk-bridge
journalctl -u bsk-bridge -n 50
curl -s http://127.0.0.1:5280/health
```

`/health` answers without a token on purpose: it exposes no data beyond whether the bridge is
alive and which binary it will call.

### If the file came from Windows

A script copied through a Windows filesystem arrives with CRLF line endings, and bash fails on
the first line before running any guard inside it. Normalise from outside:

```bash
sed -i 's/\r$//' install-host-service.sh uninstall-host-service.sh bsk-pyproxy.py
```

## 4b. Upgrade or uninstall **[host]**

The uninstaller removes exactly what the installer created, and nothing else:

```bash
sudo ./uninstall-host-service.sh --dry-run     # print the plan, change nothing
sudo ./uninstall-host-service.sh               # stop, disable, remove unit, directory and user
sudo ./uninstall-host-service.sh --keep-files  # stop and disable, keep the code and the .env
```

It refuses to run against a directory that does not contain `bsk-pyproxy.py`, and refuses the
obvious system paths (`/`, `/usr`, `/etc`, `/root`, `/home`, `/var`, `/opt`). That guard exists
because an uninstaller that trusts a variable is one mistyped path away from deleting a home
directory.

To upgrade, replace the code without losing the token:

```bash
sudo ./uninstall-host-service.sh --keep-files
sudo ./install-host-service.sh --dry-run       # check the inputs are still right
sudo ./install-host-service.sh                 # reinstalls over the kept .env
```

The `.env` survives `--keep-files`, so the token does not have to be regenerated and the calling
side keeps working.

## 5. Run it without systemd **[host]**

```bash
BSK_PROXY_TOKEN=... BSK_PROXY_BSK=/full/path/to/bsk BSK_PROXY_BIND=127.0.0.1 \
  python3 bsk-pyproxy.py
```

It prints `listening on <address>:<port>` once it accepts connections. Nothing else goes to
stdout, which is what makes it safe to supervise.

## 6. Configuration reference **[host]**

| Variable | Required | Meaning |
|---|---|---|
| `BSK_PROXY_TOKEN` | yes | Bearer token, at least 16 characters of `[A-Za-z0-9_-]` |
| `BSK_PROXY_BSK` | yes | Absolute path to the `bsk` binary |
| `BSK_PROXY_BIND` | no | Listen address, default `127.0.0.1` |
| `BSK_PROXY_PORT` | no | Listen port, default `5280` |
| `BSK_PROXY_HOME` | no | `BSK_HOME` exported to every child |
| `BSK_LOG_FILE` | no | Audit log path, one JSON line per call; empty disables it |

The process environment wins over `.env`, which wins over the defaults. A `.env` beside
`bsk-pyproxy.py` is read automatically; point `BSK_ENV_FILE` elsewhere to use another file.

## 7. Known limits

Measured on a real installation, not theory:

- **Calls in a tight sequence fail at random.** Four `open` calls back to back, repeated three
  times, passed 3/4, 3/4 and 2/4, and the failing case changed each round. The error is
  `shared page control or observation changed` ("The initial task tab changed; synchronize
  before acting"). Every case passes on its own, and the same case passes in the next round, so
  it is a race between consecutive sessions and not a property of any URL. The built-in retry
  in `openAccount()` does not cover it. Space the calls out, or drive one page per process.
- **The Google check returns the whole page as the account name.** The shipped pattern
  `^(.*)$` matches everything, so `account` holds the title, the name and the address
  concatenated. It proves the session is alive, which is what the check is for; it is not a
  clean identifier.
- **A JSON page has no title.** `reddit.com/api/me.json` reports `title: null` because the
  accessibility dump puts the payload in the root name. Text and extractors are unaffected.

## 8. What a person must do that an agent cannot

Give this list to whoever owns the desktop. It is the same list in
[AGENT-SETUP.md](AGENT-SETUP.md), from the other side.

1. Install the BrowserSkill extension and sign in to whichever services the research needs.
2. Start `bsk daemon start` in a terminal that stays open.
3. Approve the listen address for the bridge.
4. Keep the token secret, and rotate it if it is ever pasted somewhere.

Anything else on this page an agent can do, given shell access to the host.
