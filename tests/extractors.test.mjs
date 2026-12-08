import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { loadRegistry } from "../accounts.mjs";

// Fixtures captured from the live pages on 2026-12-08, stripped to the fields the
// extractors read and with the account names replaced by placeholders. They exist
// because the obvious extractor is wrong for both services, and only real markup
// shows it. The Reddit fixture keeps its field order, which is what the trap
// depends on; only the values identify nobody.
const redditJson = readFileSync(new URL("./fixtures/reddit-me-json.txt", import.meta.url), "utf8");
const githubSettings = [
  "## Example Account (example-user) settings",
  "Your personal account",
  "## Access",
].join("\n");

const registry = loadRegistry(new URL("../bsk-accounts.yml", import.meta.url).pathname);

test("the reddit extractor returns the account, never the subreddit ref", () => {
  const pattern = registry.services.get("reddit").check.account;
  const match = pattern.exec(redditJson);
  assert.ok(match, "the extractor matched nothing in the real payload");
  assert.equal(match[1], "example-account");
  assert.ok(!match[1].startsWith("t5_"), "the extractor fell into the subreddit object");
});

test("the naive extractor would have returned the subreddit ref", () => {
  // This is the trap the fixture guards: documenting it keeps the pattern honest.
  const naive = /"name":\s*"([^"]+)"/.exec(redditJson);
  assert.equal(naive[1], "t5_example");
});

test("the github extractor returns the login from the settings page", () => {
  const pattern = registry.services.get("github").check.account;
  const match = pattern.exec(githubSettings);
  assert.ok(match);
  assert.equal(match[1], "example-user");
});

test("an extractor that matches nothing returns null rather than throwing", () => {
  const pattern = registry.services.get("reddit").check.account;
  assert.equal(pattern.exec("{}"), null);
});
