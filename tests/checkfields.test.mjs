import assert from "node:assert/strict";
import { test } from "node:test";
import { classifyCheck, normaliseCheck } from "../accounts-open.mjs";

// These tests exist because the live skill file and the repository file disagree
// on the field name: the YAML spells it `logged-out`, accounts.mjs exposes
// `loggedOut`, and the first version of classifyCheck only understood one of
// them. It crashed on the other with "Cannot read properties of null".

const CAPTURE = { title: "Sign in to GitHub · GitHub", text: "" };

test("a check using the YAML field name works", () => {
  const verdict = classifyCheck(CAPTURE, { url: "u", "logged-out": ["sign in to github"], account: null });
  assert.equal(verdict, "logged-out");
});

test("a check using the camelCase field name works", () => {
  const verdict = classifyCheck(CAPTURE, { url: "u", loggedOut: ["sign in to github"], account: null });
  assert.equal(verdict, "logged-out");
});

test("a null marker list is rejected, never iterated", () => {
  assert.throws(() => classifyCheck(CAPTURE, { url: "u", loggedOut: null }), /at least one logged-out marker/);
});

test("a missing marker list is rejected", () => {
  assert.throws(() => classifyCheck(CAPTURE, { url: "u" }), /at least one logged-out marker/);
});

test("a string marker list is treated as one marker, not as characters", () => {
  const normal = normaliseCheck({ loggedOut: "sign in to github" });
  assert.deepEqual(normal.markers, ["sign in to github"]);
  assert.equal(classifyCheck(CAPTURE, { loggedOut: "sign in to github" }), "logged-out");
});

test("markers are matched case insensitively", () => {
  assert.equal(classifyCheck(CAPTURE, { loggedOut: ["SIGN IN TO GITHUB"] }), "logged-out");
});

test("a null capture does not throw, and reads as usable", () => {
  // Nothing to match means no refusal was seen, which is the same verdict a page
  // with no marker gets: do not escalate on an absence of evidence.
  assert.deepEqual(classifyCheck(null, { loggedOut: ["sign in"] }), { status: "logged-in", account: null });
});

test("a blocked marker is reported as blocked, not logged-out", () => {
  const page = { title: "You've been blocked by network security.", text: "" };
  assert.equal(classifyCheck(page, { loggedOut: ["blocked by network security"] }), "blocked");
});

test("an account extractor wins when no marker fired", () => {
  const page = { title: "Your profile", text: "Example Account (example-user) settings" };
  const verdict = classifyCheck(page, { loggedOut: ["sign in to github"], account: /\(([A-Za-z0-9-]+)\) settings/ });
  assert.deepEqual(verdict, { status: "logged-in", account: "example-user" });
});
