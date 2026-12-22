# bsk-bridge

An HTTP bridge to the [BrowserSkill](https://github.com/Tencent/BrowserSkill) CLI (`bsk`), plus a
declarative adapter that picks between an anonymous browser session and a signed-in profile
per service.

## Answer in three lines

Run `bsk-pyproxy.py` on the machine that owns the browser, install it with
`install-host-service.sh`, and point your agent at it with `BSK_BRIDGE_URL` and
`BSK_BRIDGE_TOKEN`. The agent then calls `openAccount()` with a `bsk-accounts.yml` that lists
which services need the signed-in profile. Everything host-specific stays in configuration;
this repository ships no address, path, token or account.

## Who this is for

An agent that runs somewhere it cannot reach the browser daemon: a container, another machine
on a private network, a sandbox without access to the host's named pipes. If your process can
run `bsk` directly, you do not need this.

## What it does and does not do

| Does | Does not |
|---|---|
| Exposes 34 allowlisted `bsk` commands over authenticated HTTP | Log in, store credentials or capture cookies |
| Returns exact field reads, extracted tables and captured requests | Perform write actions (post, comment, open an issue) |
| Sends key presses and `--no-clear` fills on request | Bypass Chrome's or the page's own input rules |
| Scrolls a page or virtualized grid with wheel deltas on request | Make a non-focusable grid react to a key press |
| Retrieves suspended operations and resolves native dialogs on request | Decide a dialog automatically |
| Borrows and returns a user tab on explicit request | Bypass the browser's confirmation prompt |
| Targets an owned task tab by `tabId` after a page opens another tab | Target a user tab or another session's tab without a borrow |
| Picks incognito or the signed-in profile per service | Perform write actions (post, comment, open an issue) |
| Verifies a session before trusting it | Replace `bsk` for a caller that can already reach it |
| Escalates to the profile only when the site refuses the anonymous browser | Hide your IP address or make scraping anonymous on the network |

## Quick start

On the host that runs the browser:

```bash
sudo BSK_PROXY_TOKEN=$(openssl rand -hex 32) \
     BSK_PROXY_BSK=/full/path/to/bsk \
     ./install-host-service.sh
```

`.env.example` lists every setting the proxy reads, each commented, with no value except the two
safe defaults. To upgrade or remove the service, `./uninstall-host-service.sh --dry-run` first.

On the calling side:

```bash
export BSK_BRIDGE_URL=http://<host>:5280
export BSK_BRIDGE_TOKEN=<the token you set>
export BSK_BROWSER_INSTANCE=<instance id from `node bsk-client.mjs browsers`>
node bsk-client.mjs status
```

Then, in code:

```js
import { loadRegistry, serviceForHost } from "./accounts.mjs";
import { openAccount } from "./accounts-open.mjs";

const registry = loadRegistry("./bsk-accounts.yml");
const url = "https://www.reddit.com/r/selfhosted/";
const page = await openAccount(url, { registry, inspect: serviceForHost(registry, url) });
console.log(page.mode, page.account, page.title);
```

## Documentation

- **[docs/HOST-SETUP.md](docs/HOST-SETUP.md)**: everything that belongs to the machine running
  the browser, including the parts a human must do by hand.
- **[docs/AGENT-SETUP.md](docs/AGENT-SETUP.md)**: an executable checklist for an agent setting
  this up in its own environment, ending with the steps only the human can do.
- **[docs/ACCOUNTS.md](docs/ACCOUNTS.md)**: the registry schema, how to add a service, and the
  traps already measured.
- **[docs/SECURITY.md](docs/SECURITY.md)**: the trust boundary, what the token protects, and
  what it does not.

## Dependency and licence

This project talks to the BrowserSkill CLI and its browser extension, by Tencent. It does not
include, modify or redistribute their code; it invokes the `bsk` binary. You need BrowserSkill
installed and running under its own licence and terms, and the browser extension is what
actually performs each action.

This repository's own code is MIT, see [LICENSE](LICENSE).

## Tests

```bash
python3 -m unittest discover -s tests -t .   # host side
npm test                                     # calling side
python3 tests/mutation_check.py              # proves the tests catch regressions
ruff check .                                 # Python lint
ruff format --check .                        # Python formatting
mypy bsk_bridge                              # Python type check
```

The suites need no browser, no daemon and no network: the host side is driven through a fake
`bsk` binary, and the calling side through a fake bridge.
