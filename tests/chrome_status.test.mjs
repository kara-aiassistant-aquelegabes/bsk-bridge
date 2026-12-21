// Pin the ready/not-ready decision in chrome.mjs without needing a browser.
//
// The status command asks the bridge two questions and then decides whether the
// tooling is usable. The branch that matters is "bridge reachable, browser
// closed": measured 2026-12-08, that state answers every open with "requested
// browser is not connected", so it must NOT exit 0 even though the bridge is up.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

// chrome.mjs lives in the web-research skill, not in this repository: the
// bridge is the server, the skill is one consumer of it.
const SKILL_SCRIPT = "/root/.dsh/skills/web-research/scripts/chrome.mjs";

test("the skill script exists where this test expects it", { skip: !existsSync(SKILL_SCRIPT) }, () => {
  assert.ok(existsSync(SKILL_SCRIPT), `${SKILL_SCRIPT} is missing`);
});

const SRC = existsSync(SKILL_SCRIPT) ? readFileSync(SKILL_SCRIPT, "utf8") : "";

/** The assertions below read the skill script; skip them on a runner without it. */
const skipWithoutScript = !existsSync(SKILL_SCRIPT);

/** The exact expression chrome.mjs uses to count connected browsers. */
/** Count the connected browsers in a status reply. */
function connectedFrom(statusStdout) {
  return Number(/browsers connected\s+(\d+)/.exec(statusStdout)?.[1] ?? 0);
}

const STATUS_WITH_ONE = "daemon version 0.6.0\nbrowsers connected  1\nactive sessions 0";
const STATUS_WITH_NONE = "daemon version 0.6.0\nbrowsers connected  0\nactive sessions 0";

test("the count parses the real output, with its two spaces", () => {
  assert.equal(connectedFrom(STATUS_WITH_ONE), 1);
  assert.equal(connectedFrom(STATUS_WITH_NONE), 0);
});

test("the script counts with that same pattern", { skip: skipWithoutScript }, () => {
  assert.match(SRC, /\/browsers connected\\s\+\(\\d\+\)\//);
});

test("the script treats a reachable bridge with no browser as not ready", { skip: skipWithoutScript }, () => {
  assert.match(SRC, /const ready = payload\.ok && connected > 0 && !resolved\.candidates;\s*process\.exit\(ready \? 0 : 1\)/);
});

test("the script tells the human what to open", { skip: skipWithoutScript }, () => {
  assert.match(SRC, /WAITING ON A HUMAN/);
  assert.match(SRC, /Opening it is a human step/);
});

test("the waiting message names the instance id check", { skip: skipWithoutScript }, () => {
  assert.match(SRC, /BSK_BROWSER_INSTANCE/);
});

test("the script fails on multiple browsers instead of taking the first", { skip: skipWithoutScript }, () => {
  assert.match(SRC, /found\.length > 1/);
  assert.match(SRC, /more than one browser connected/);
  assert.doesNotMatch(SRC, /first of \$\{found\.length\}/);
});
