// accounts-open.mjs — read a URL as the right account.
//
// The rule, set by the operator on 2026-12-08: the anonymous browser goes first,
// and the signed-in profile only enters when the site refuses the anonymous one.
// The escalation is announced on stderr, because reading through an account
// leaves a trail in that account's history.
//
// What this module owns:
//   - choosing the mode from the registry (escalate / linked / anon)
//   - probing the session against the declared check endpoint
//   - escalating on "logged-out" and on "blocked"
//   - closing every session it opened, in a finally
//   - parsing the accessibility dump into title, text and links

import { exec } from "./bsk-client.mjs";

/** The open reply starts with `[state session=<id> tab=<id> ...]`. */
export function sessionIdOf(stdout = "") {
  return /session=([A-Za-z0-9_-]+)/.exec(stdout)?.[1] ?? null;
}

/** Split the accessibility dump into a title, readable text and links. */
export function parse(body) {
  const title = /^\s*RootWebArea "([^"\n]*)"/m.exec(body)?.[1] ?? null;
  const lines = body
    .split("\n")
    .filter(
      (line) =>
        !line.startsWith("@vom") &&
        !line.startsWith("@view") &&
        !line.startsWith("@layers"),
    );

  const links = [];
  for (const line of lines) {
    const m = /^\s*@e\d+ link "([^"]*)"(?:\s*\[[^\]]*\])*\s*(?:\[→ ([^\]]+)\])?/.exec(line);
    if (m) links.push({ text: m[1].trim(), target: m[2] ?? null });
  }

  // Chrome repeats each sentence as a paragraph and again per inline run, and
  // indents inside the string. Drop a StaticText the surrounding block already
  // carried, collapse the whitespace, keep headings marked.
  const clean = (s) =>
    s
      .replace(/^"/, "")
      .replace(/"$/, "")
      .replace(/\\"/g, '"')
      .replace(/\s*\n\s*/g, " ")
      .replace(/\s{2,}/g, " ")
      .trim();

  const blocks = [];
  for (const line of lines) {
    const m = /^\s*(?:@e\d+\s+)?(heading|paragraph|listitem|article|blockquote|code|StaticText)\b\s*(.*)$/.exec(line);
    if (!m) continue;
    const kind = m[1];
    const value = clean(m[2]);
    if (!value) continue;
    if (kind === "StaticText") {
      const heard = blocks.map((b) => b.value).join(" ");
      if (heard.includes(value)) continue;
      if (blocks.length && blocks[blocks.length - 1].kind === "inline") {
        blocks[blocks.length - 1].value += ` ${value}`;
        continue;
      }
      blocks.push({ kind: "inline", value });
      continue;
    }
    blocks.push({ kind, value });
  }

  const text = blocks
    .map((b) => (b.kind === "heading" ? `## ${b.value}` : b.value))
    .join("\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();

  return { title, text, links };
}

/**
 * Normalise a check block so the caller never has to know which field style it
 * came in. The schema spells the list `logged-out` (YAML), accounts.mjs exposes
 * it as `loggedOut`, and a hand-written block copied from a doc may carry either.
 * Accept both, and accept a single string as a one-item list: a check that
 * silently iterates a string compares one character at a time and matches
 * everything, which is worse than failing.
 */
export function normaliseCheck(check) {
  if (!check) return null;
  const raw = check.loggedOut ?? check["logged-out"] ?? [];
  const markers = (Array.isArray(raw) ? raw : [raw])
    .filter((m) => typeof m === "string")
    .map((m) => m.toLowerCase())
    .filter(Boolean);
  return { url: check.url, markers, account: check.account ?? null };
}

/**
 * Classify a capture against the service check.
 *
 * `blocked` is folded into the same decision as `logged-out` in the caller:
 * a bot challenge to the anonymous browser says it is not enough.
 */
export function classifyCheck(capture, check) {
  const normal = normaliseCheck(check);
  if (!normal) throw new Error("classifyCheck needs a check block");
  if (normal.markers.length === 0) {
    throw new Error("a check block needs at least one logged-out marker");
  }
  const hay = `${capture?.title ?? ""} ${capture?.text ?? ""}`.toLowerCase();
  for (const marker of normal.markers) {
    if (hay.includes(marker)) {
      return marker.includes("block") || marker.includes("prove your humanity") ? "blocked" : "logged-out";
    }
  }
  if (normal.account) {
    const m = normal.account.exec(`${capture?.title ?? ""}\n${capture?.text ?? ""}`);
    if (m && m[1]) return { status: "logged-in", account: m[1] };
  }
  // No marker fired and no account was extracted: treat it as usable rather than
  // escalating on a page that simply does not print a name.
  return normal.account ? "unknown" : { status: "logged-in", account: null };
}

/** Return the configured browser instance id. */
function bskBrowser() {
  // The instance id, never the browser name: measured 2026-12-08, `--browser
  // chrome` is refused while `bsk browsers` prints exactly that.
  const browser = process.env.BSK_BROWSER_INSTANCE;
  if (!browser) {
    throw new Error("BSK_BROWSER_INSTANCE is not set: use the instance id from `bsk-client.mjs browsers`");
  }
  return browser;
}

/** Close a session without hiding the page content on failure. */
async function closeQuietly(sessionId) {
  if (!sessionId) return;
  try {
    await exec("close session", { sessionId });
  } catch {
    // Closing is best effort: a failed close must not hide the page content.
  }
}

/** One `open`, one fresh scope, one closed session. */
async function readOnce(url, { scope, linked, failOnSecond } = {}) {
  const freshScope = `${scope}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`;
  const reply = await exec("open", {
    url,
    noFocus: 1,
    browser: bskBrowser(),
    scope: freshScope,
    ...(linked ? {} : { incognito: 1 }),
  });
  if (failOnSecond && failOnSecond()) {
    throw new Error("open refused by the browser");
  }
  if (!reply.ok) {
    const first = (reply.error ?? "").split("\n")[0];
    const details = /^details: (.+)$/m.exec(reply.error ?? "")?.[1];
    throw new Error(details && !first.includes(details) ? `${first} [${details}]` : first);
  }
  const sessionId = sessionIdOf(reply.stdout);
  try {
    return { ...parse(reply.stdout ?? ""), sessionId, scope: freshScope, linked: Boolean(linked) };
  } finally {
    await closeQuietly(sessionId);
  }
}

/**
 * Read a URL as the account the registry says is needed, or anonymously.
 *
 * @param {string} url
 * @param {object} opts
 * @param {object} opts.registry   result of loadRegistry()
 * @param {object} [opts.inspect]  service entry for the URL, from serviceForHost()
 * @param {boolean} [opts.linked]  skip the anonymous attempt
 * @param {string} [opts.scope]    scope prefix, one per task
 * @param {(line: string) => void} [opts.log]  where the escalation notice goes
 * @returns {Promise<{title, text, links, mode, escalated, account, sessionId}>}
 */
export async function openAccount(url, opts) {
  const {
    registry,
    inspect,
    linked = false,
    scope = "account",
    log = (line) => process.stderr.write(`${line}\n`),
  } = opts;
  if (!registry) throw new Error("openAccount needs { registry }");

  const service = inspect === undefined ? undefined : inspect;
  const mode = linked ? "linked" : service?.mode ?? "anon";

  if (mode === "linked") {
    const page = await readOnce(url, { scope, linked: true });
    return finish(page, { escalated: false, account: await probeAccount(service, scope) });
  }

  const anon = await readOnce(url, { scope, linked: false });
  if (mode === "anon" || !service?.check) {
    return finish(anon, { escalated: false, account: null });
  }

  // The anonymous verdict decides whether the profile is needed at all.
  const anonVerdict = await classifyFor(service, scope, false);
  if (anonVerdict.status === "logged-in") {
    return finish(anon, { escalated: false, account: anonVerdict.account });
  }

  log(`escalated to the signed-in profile: ${service.name} answered "${anonVerdict.status}" anonymously`);
  const signed = await readOnce(url, { scope, linked: true });
  const signedVerdict = await classifyFor(service, scope, true);
  if (signedVerdict.status !== "logged-in") {
    log(`escalation did not help: ${service.name} still answers "${signedVerdict.status}" with the profile`);
  }
  return finish(signed, { escalated: true, account: signedVerdict.account });
}

/** Read the check page and classify it for one service. */
async function classifyFor(service, scope, linked) {
  const page = await readOnce(service.check.url, { scope: `${scope}-check`, linked });
  const verdict = classifyCheck(page, service.check);
  return typeof verdict === "object" ? verdict : { status: verdict, account: null };
}

/** Return the account name shown by the check page, when present. */
async function probeAccount(service, scope) {
  if (!service?.check) return null;
  const verdict = await classifyFor(service, scope, true);
  return verdict.account ?? null;
}

/** Shape the final page result for the caller. */
function finish(page, { escalated, account }) {
  return {
    title: page.title,
    text: page.text,
    links: page.links,
    mode: page.linked ? "signed-in" : "incognito",
    escalated,
    account: account ?? null,
    sessionId: page.sessionId,
  };
}
