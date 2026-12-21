import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, test } from "node:test";
import { startFakeBridge } from "./fake-bridge.mjs";

// The fake bridge answers `open` per URL in both modes, so the escalation logic
// is exercised without a browser. What each URL returns is what the same URLs
// really returned on 2026-12-08; the Reddit payload is the captured fixture, not
// a hand-written stand-in, because field order is exactly what the extractor
// depends on.
const REDDIT_ME = readFileSync(new URL("./fixtures/reddit-me-json.txt", import.meta.url), "utf8");

const PAGES = {
  "https://www.reddit.com/r/selfhosted/": {
    incognito: 'L1 page\n  RootWebArea "Reddit - Prove your humanity"\n    paragraph "Complete the challenge below"',
    linked: 'L1 page\n  RootWebArea "Alternativas Auto-Hospedadas"\n    heading "r/selfhosted"',
  },
  "https://www.reddit.com/api/me.json": {
    incognito: 'L1 page\n  RootWebArea "You\'ve been blocked by network security."',
    // The real dump puts the JSON in StaticText: RootWebArea cuts at the first
    // escaped quote, so a fixture that nests the payload inside the title would
    // test a shape the browser never produces.
    linked: `L1 page\n  RootWebArea "{"\\\n  StaticText "${REDDIT_ME.replace(/"/g, '\\"').slice(0, 4000)}"`,
  },
  "https://github.com/settings/profile": {
    incognito: 'L1 page\n  RootWebArea "Sign in to GitHub · GitHub"',
    linked: 'L1 page\n  RootWebArea "Your profile"\n    heading "Example Account (example-user) settings"',
  },
  "https://example.com": {
    incognito: 'L1 page\n  RootWebArea "Example Domain"\n    paragraph "for use in documentation"',
    linked: 'L1 page\n  RootWebArea "Example Domain"',
  },
};

let bridge;
let openAccount;
let loadRegistry;
let registry;
const log = [];

/** Read the recorded session open calls from the fake bridge log. */
function sessionsOpen() {
  return bridge.calls.filter((c) => c.body.command === "open").length
    - bridge.calls.filter((c) => c.body.command === "close session").length;
}

before(async () => {
  bridge = await startFakeBridge({
    open: (body) => {
      const page = PAGES[body.url];
      if (!page) return { ok: false, error: "no fixture for this url" };
      const variant = body.incognito ? page.incognito : page.linked;
      return { ok: true, stdout: `[state session=s${bridge.calls.length} tab=1]\n${variant}` };
    },
    "close session": () => ({ ok: true, stdout: "closed" }),
  });
  process.env.BSK_BRIDGE_URL = bridge.url;
  process.env.BSK_BRIDGE_TOKEN = "t".repeat(24);
  process.env.BSK_BROWSER_INSTANCE = "fake-instance";
  ({ openAccount } = await import("../accounts-open.mjs"));
  ({ loadRegistry } = await import("../accounts.mjs"));
  registry = loadRegistry(new URL("../bsk-accounts.yml", import.meta.url).pathname);
});

after(async () => {
  await bridge.close();
});

/** Return the service entry used by URL-based tests. */
function inspect(url) {
  const host = new URL(url).hostname;
  for (const service of registry.services.values()) {
    if (service.domains.some((d) => host === d || host.endsWith(`.${d}`))) return service;
  }
  return null;
}

test("a blocked anonymous browser escalates to the signed-in profile", async () => {
  const url = "https://www.reddit.com/r/selfhosted/";
  const page = await openAccount(url, { registry, inspect: inspect(url), log: (l) => log.push(l) });
  assert.equal(page.escalated, true);
  assert.equal(page.mode, "signed-in");
  assert.equal(page.account, "example-account");
  assert.match(page.title, /Alternativas/);
  assert.ok(log.some((l) => /escalated to the signed-in profile/.test(l)));
});

test("a reddit check returns the account, never the t5 ref", async () => {
  const url = "https://www.reddit.com/r/selfhosted/";
  const page = await openAccount(url, { registry, inspect: inspect(url), log: () => {} });
  assert.equal(page.account, "example-account");
  assert.ok(!page.account.startsWith("t5_"));
});

test("an explicit linked call skips the anonymous attempt", async () => {
  const url = "https://github.com/settings/profile";
  const before = bridge.calls.length;
  const page = await openAccount(url, { registry, inspect: inspect(url), linked: true, log: () => {} });
  assert.equal(page.mode, "signed-in");
  const opens = bridge.calls.slice(before).filter((c) => c.body.command === "open");
  assert.ok(opens.every((c) => !c.body.incognito), "an anonymous attempt was made anyway");
  assert.equal(page.account, "example-user");
});

test("an unblocked page stays anonymous and never touches the profile", async () => {
  const url = "https://example.com";
  const before = bridge.calls.length;
  const page = await openAccount(url, { registry, inspect: inspect(url), log: () => {} });
  assert.equal(page.mode, "incognito");
  assert.equal(page.escalated, false);
  const opens = bridge.calls.slice(before).filter((c) => c.body.command === "open");
  assert.ok(opens.every((c) => c.body.incognito));
});

test("every session opened is closed", async () => {
  await openAccount("https://www.reddit.com/r/selfhosted/", {
    registry,
    inspect: inspect("https://www.reddit.com/r/selfhosted/"),
    log: () => {},
  });
  assert.equal(sessionsOpen(), 0, "a session was left open");
});

test("a service with mode anon never escalates even when blocked", async () => {
  const reg = {
    services: new Map([
      ["reddit", { ...registry.services.get("reddit"), mode: "anon" }],
    ]),
  };
  const url = "https://www.reddit.com/r/selfhosted/";
  const page = await openAccount(url, { registry: reg, inspect: reg.services.get("reddit"), log: () => {} });
  assert.equal(page.escalated, false);
  assert.equal(page.mode, "incognito");
});

test("a failed open closes nothing extra and reports the reason", async () => {
  const before = bridge.calls.length;
  await assert.rejects(
    () => openAccount("https://unknown.example/x", { registry, inspect: null, log: () => {} }),
    /no fixture for this url/,
  );
  const opens = bridge.calls.slice(before).filter((c) => c.body.command === "open").length;
  const closes = bridge.calls.slice(before).filter((c) => c.body.command === "close session").length;
  assert.equal(opens, 1);
  assert.equal(closes, 0);
});
