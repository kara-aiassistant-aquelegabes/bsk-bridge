# Accounts

The registry decides one thing: for a given URL, should the call go out anonymously or through
the signed-in profile. It is a YAML file so that adding a service is an edit, not a code change.

## The shape

```yaml
services:
  reddit:
    domains: [reddit.com]
    mode: escalate
    check:
      url: https://www.reddit.com/api/me.json
      logged-out: ["blocked by network security", "prove your humanity"]
      account: 'total_karma"\s*:\s*\d+[^}]*?"name"\s*:\s*"([^"]+)"'
```

| Key | Required | Meaning |
|---|---|---|
| `domains` | yes | Host suffixes. `reddit.com` matches `reddit.com` and `www.reddit.com`, never `notreddit.com`. The longest matching suffix wins. |
| `mode` | yes | `escalate`, `linked` or `anon`. |
| `check` | for `escalate` | How to tell a live session from an anonymous one. |
| `check.url` | yes | Page or endpoint that reveals the session. |
| `check.logged-out` | yes | Markers meaning "the anonymous browser is not enough". Case-insensitive, matched against title plus text. |
| `check.account` | no | Regex whose first capture group is the account name. |

## The three modes

| Mode | Behaviour | Use for |
|---|---|---|
| `escalate` | Try anonymous, check the session, escalate only if the check says `logged-out` or `blocked` | A service that mostly serves public pages but blocks or walls some of them |
| `linked` | Always the signed-in profile, no anonymous attempt | A service you only ever read while signed in |
| `anon` | Never escalates, even when the page is a wall | A service where using the account would be inappropriate |

The operator's rule, from 2026-12-08: **anonymous first, the profile only when the site
refuses**. `escalate` is the mode that encodes it. Choosing `linked` skips the anonymous
attempt and should be a deliberate decision, because every page read that way lands in the
account's history.

## Writing a session check

The check runs before you trust either mode, so it must answer "is this browser signed in?"
without a token, a cookie of its own, or an API key.

### Prefer a page, not an API, when the API wants a header

Measured 2026-12-08: `https://api.github.com/user` answers
`{"message": "Requires authentication", "status": "401"}` **even through the signed-in profile**,
because the API authenticates with an `Authorization` header that a browser session does not
carry. The browser has the cookie; the API does not want it.

```
api.github.com/user          -> 401 in both modes        (wrong tool)
github.com/settings/profile  -> "Sign in to GitHub" vs "## Example Account (...) settings"
```

### A block is a refusal, not an absence

Reddit answers `You've been blocked by network security` to the anonymous browser. That is not
"logged out", but the decision is the same: the anonymous browser cannot be used, so the profile
enters. Both `logged-out` and `blocked` escalate.

### Anchor the extractor on a field that only the account has

Reddit's `/api/me.json` nests a subreddit object whose `"name"` is a ref like `t5_example`, and
that object comes **before** the account. Two extractors that look right are wrong:

```
"name":\s*"([^"]+)"                                  -> t5_example    (subreddit)
"kind":\s*"t2".*?"name":\s*"([^"]+)"                 -> t5_example    (still the subreddit)
total_karma"\s*:\s*\d+[^}]*?"name":\s*"([^"]+)"      -> example-account
```

The `[^}]` matters: a greedy `.*?` crosses into the subreddit when the field order differs.
`tests/extractors.test.mjs` pins the real payload, so a future edit that reintroduces the
naive pattern fails there.

### Keep the marker specific

A marker is matched in the page title and text, so a word common in normal content will
escalate every page. `"sign in"` alone inside a thread about login pages is a false positive;
`"sign in to github"` is not.

## Adding a service

1. Open the site in both modes and note what each shows:

```bash
node scripts/chrome.mjs open <url> --json              # anonymous
node scripts/chrome.mjs open <url> --linked --json     # signed-in
```

2. Pick the marker that appears only when anonymous, and, if the page prints one, the account.
3. Write the entry, then load the file to validate it:

```bash
node -e 'import("./accounts.mjs").then(m=>m.loadRegistry("./bsk-accounts.yml"))'
```

4. Run one call in each mode and confirm the verdict:

```bash
node -e '
import("./accounts.mjs").then(async ({ loadRegistry, serviceForHost }) => {
  const { openAccount } = await import("./accounts-open.mjs");
  const registry = loadRegistry("./bsk-accounts.yml");
  const url = process.argv[1];
  console.log(await openAccount(url, { registry, inspect: serviceForHost(registry, url) }));
});' "<url>"
```

## What the registry cannot see

- **Whether the account can read a specific page.** A signed-in session that lacks permission
  looks the same as one that has it, until the page comes back a 404.
- **Whether the page is personalised.** Vote counts, sort orders and recommendations change once
  signed in. A number gathered in `linked` mode is what the account sees.
- **A title for a page whose body is JSON.** Measured 2026-12-08: `reddit.com/api/me.json` returns
  `title: null` because the accessibility dump names the root with the payload itself, which the
  parser cuts at the first quote. The text and the extractor are unaffected, so the session check
  works; do not read `title` as proof of what loaded on such pages.
- **What the account is not allowed to touch.** The registry routes reads. It never grants the
  right to open someone's mail, bank or messages because the profile happens to be there.
