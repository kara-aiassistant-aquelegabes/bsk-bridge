import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { loadRegistry, serviceForHost } from "../accounts.mjs";

const dir = mkdtempSync(join(tmpdir(), "bsk-registry-"));
let n = 0;
/** Write a registry fixture and return its path. */
function fixture(yaml) {
  const file = join(dir, `reg-${n++}.yml`);
  writeFileSync(file, yaml);
  return file;
}

const GOOD = `services:
  reddit:
    domains: [reddit.com, www.reddit.com]
    mode: escalate
    check:
      url: https://www.reddit.com/api/me.json
      logged-out: ["blocked by network security", "prove your humanity"]
      account: '"kind"\\s*:\\s*"t2".*?"name"\\s*:\\s*"([^"]+)"'
  example:
    domains: [example.com]
    mode: anon
`;

test("a good registry loads and freezes its services", () => {
  const { services } = loadRegistry(fixture(GOOD));
  assert.deepEqual([...services.keys()], ["reddit", "example"]);
  const reddit = services.get("reddit");
  assert.equal(reddit.mode, "escalate");
  assert.deepEqual(reddit.domains, ["reddit.com", "www.reddit.com"]);
  assert.ok(Object.isFrozen(reddit));
  assert.ok(Object.isFrozen(reddit.check));
});

test("a service with an unknown mode fails naming the line", () => {
  const file = fixture(`services:\n  x:\n    domains: [x.com]\n    mode: sometimes\n`);
  assert.throws(() => loadRegistry(file), /reg-\d+\.yml:4: unknown mode "sometimes"/);
});

test("a regex that does not compile fails naming the line", () => {
  const file = fixture(
    `services:\n  x:\n    domains: [x.com]\n    mode: escalate\n    check:\n      url: https://x.com\n      logged-out: ["sign in"]\n      account: "([unclosed"\n`,
  );
  assert.throws(() => loadRegistry(file), /:8: account pattern does not compile/);
});

test("a duplicated service fails", () => {
  const file = fixture(`services:\n  x:\n    domains: [x.com]\n    mode: anon\n  x:\n    domains: [y.com]\n    mode: anon\n`);
  assert.throws(() => loadRegistry(file), /:5: duplicate key "x"/);
});

test("an unknown key fails instead of being ignored", () => {
  const file = fixture(`services:\n  x:\n    domains: [x.com]\n    mode: anon\n    modes: typo\n`);
  assert.throws(() => loadRegistry(file), /unknown key "modes" in service "x"/);
});

test("escalate without a check fails", () => {
  const file = fixture(`services:\n  x:\n    domains: [x.com]\n    mode: escalate\n`);
  assert.throws(() => loadRegistry(file), /mode escalate but declares no check/);
});

test("an empty domains list fails", () => {
  const file = fixture(`services:\n  x:\n    domains: []\n    mode: anon\n`);
  assert.throws(() => loadRegistry(file), /needs a non-empty domains list/);
});

test("a missing file fails with the path", () => {
  assert.throws(() => loadRegistry(join(dir, "nope.yml")), /cannot read .*nope\.yml/);
});

test("the shipped registry example loads", () => {
  const { services } = loadRegistry(new URL("../bsk-accounts.yml", import.meta.url).pathname);
  assert.ok(services.has("reddit"));
  assert.ok(services.has("github"));
  assert.ok(services.has("google"));
});

test("the service is found by domain suffix, not by substring", () => {
  const { services } = loadRegistry(fixture(GOOD));
  const reg = { services };
  assert.equal(serviceForHost(reg, "https://www.reddit.com/r/x")?.name, "reddit");
  assert.equal(serviceForHost(reg, "https://reddit.com")?.name, "reddit");
  assert.equal(serviceForHost(reg, "https://notreddit.com")?.name ?? null, null);
  assert.equal(serviceForHost(reg, "not a url")?.name ?? null, null);
});

test("a longer domain wins over a shorter one", () => {
  const file = fixture(
    `services:\n  broad:\n    domains: [example.com]\n    mode: anon\n  narrow:\n    domains: [api.example.com]\n    mode: anon\n`,
  );
  const reg = loadRegistry(file);
  assert.equal(serviceForHost(reg, "https://api.example.com/v1")?.name, "narrow");
  assert.equal(serviceForHost(reg, "https://www.example.com/")?.name, "broad");
});
