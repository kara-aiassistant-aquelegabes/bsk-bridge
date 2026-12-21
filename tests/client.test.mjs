import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { startFakeBridge } from "./fake-bridge.mjs";

// The client reads its endpoint and token from the environment, so the tests set
// them before importing the module.
let bridge;
let client;

before(async () => {
  bridge = await startFakeBridge({
    status: (body) => {
      if (body._force === "fail") {
        return { ok: false, error: "browser rejected the underlying CDP call", code: 1, durationMs: 3 };
      }
      if (body._force === "refused") {
        return { __status: 400, ok: false, error: "unknown command: status" };
      }
      return { ok: true, stdout: "daemon version 1.0", durationMs: 5 };
    },
    open: (body) => ({ ok: true, stdout: `open ${body.url}`, durationMs: 7 }),
  });
  process.env.BSK_BRIDGE_URL = bridge.url;
  process.env.BSK_BRIDGE_TOKEN = "t".repeat(24);
  client = await import("../bsk-client.mjs");
});

after(async () => {
  await bridge.close();
});

test("exec returns the parsed reply and sends the bearer token", async () => {
  const out = await client.exec("status");
  assert.equal(out.ok, true);
  assert.match(out.stdout, /daemon version/);
  assert.equal(bridge.calls.at(-1).auth, `Bearer ${"t".repeat(24)}`);
});

test("exec forwards extra fields in the body", async () => {
  const out = await client.exec("open", { url: "https://example.com", noFocus: 1 });
  assert.equal(out.stdout, "open https://example.com");
  const sent = bridge.calls.at(-1).body;
  assert.equal(sent.command, "open");
  assert.equal(sent.url, "https://example.com");
});

test("exec forwards tab borrow and tab return", async () => {
  const borrowed = await client.exec("tab borrow", {
    sessionId: "s1",
    tabId: 7,
    timeoutMs: 5000,
  });
  assert.equal(borrowed.ok, true);
  assert.deepEqual(bridge.calls.at(-1).body, {
    command: "tab borrow",
    sessionId: "s1",
    tabId: 7,
    timeoutMs: 5000,
  });
  const returned = await client.exec("tab return", {
    sessionId: "s1",
    tabId: 7,
  });
  assert.equal(returned.ok, true);
  assert.deepEqual(bridge.calls.at(-1).body, {
    command: "tab return",
    sessionId: "s1",
    tabId: 7,
  });
});

test("exec forwards press and fill noClear", async () => {
  const pressed = await client.exec("press", {
    sessionId: "s1",
    key: "Escape",
    ref: "@e3",
    noPopupTracking: true,
    observation: "obs-1",
  });
  assert.equal(pressed.ok, true);
  assert.deepEqual(bridge.calls.at(-1).body, {
    command: "press",
    sessionId: "s1",
    key: "Escape",
    ref: "@e3",
    noPopupTracking: true,
    observation: "obs-1",
  });
  const filled = await client.exec("fill", {
    sessionId: "s1",
    selector: "#x",
    value: "abc",
    noClear: true,
  });
  assert.equal(filled.ok, true);
  assert.deepEqual(bridge.calls.at(-1).body, {
    command: "fill",
    sessionId: "s1",
    selector: "#x",
    value: "abc",
    noClear: true,
  });
});

test("a refused command throws with the proxy message", async () => {
  await assert.rejects(() => client.exec("status", { _force: "refused" }), /unknown command/);
});

test("a command outside the client list is never sent", async () => {
  const before = bridge.calls.length;
  await assert.rejects(() => client.exec("rm -rf /"), /not an allowed command/);
  assert.equal(bridge.calls.length, before, "a rejected command reached the network");
});

test("a failed bsk call returns ok:false instead of throwing", async () => {
  const out = await client.exec("status", { _force: "fail" });
  assert.equal(out.ok, false);
  assert.match(out.error, /CDP/);
});

test("failure reads bsk's JSON error from stdout", () => {
  const info = client.failure({
    ok: false,
    stdout: JSON.stringify({
      code: "dialog_pending",
      message: "needs a decision",
      hint: "decide the dialog",
      data: { effect_state: "unknown", dispatched: false, operation_id: "op-1" },
    }),
  });
  assert.equal(info.code, "dialog_pending");
  assert.equal(info.message, "needs a decision");
  assert.equal(info.hint, "decide the dialog");
  assert.equal(info.details.operation_id, "op-1");
  assert.equal(info.effectState, "unknown");
  assert.equal(info.dispatched, false);
  assert.equal(client.failure({ ok: true, stdout: "" }), null);
});

test("failure accepts the proxy's structured error fields", () => {
  const info = client.failure({
    ok: false,
    errorCode: "bsk_unavailable",
    error: "bsk executable not found",
  });
  assert.equal(info.code, "bsk_unavailable");
  assert.equal(info.message, "bsk executable not found");
});

test("a missing endpoint fails loudly instead of defaulting to a host", async () => {
  const saved = process.env.BSK_BRIDGE_URL;
  delete process.env.BSK_BRIDGE_URL;
  await assert.rejects(() => client.exec("status"), /BSK_BRIDGE_URL/);
  process.env.BSK_BRIDGE_URL = saved;
});

test("a missing token fails loudly", async () => {
  const saved = process.env.BSK_BRIDGE_TOKEN;
  delete process.env.BSK_BRIDGE_TOKEN;
  await assert.rejects(() => client.exec("status"), /BSK_BRIDGE_TOKEN|token/i);
  process.env.BSK_BRIDGE_TOKEN = saved;
});

test("the allowed command list matches the proxy allowlist", async () => {
  const fs = await import("node:fs/promises");
  const src = await fs.readFile(new URL("../bsk_bridge/commands.py", import.meta.url), "utf8");
  const start = src.indexOf("_COMMANDS: dict[str, CommandBuilder] = {");
  const block = src.slice(start, src.indexOf("\n}", start));
  const proxyCommands = [...block.matchAll(/^\s{4}"([^"]+)":/gm)].map((m) => m[1]).sort();
  assert.deepEqual([...client.ALLOWED_COMMANDS].sort(), proxyCommands);
});

test("the CLI accepts a command made of more than one word", async () => {
  const { execFile } = await import("node:child_process");
  const { promisify } = await import("node:util");
  const { fileURLToPath } = await import("node:url");
  const run = promisify(execFile);
  const { stdout } = await run(
    process.execPath,
    ["bsk-client.mjs", "session", "list"],
    {
      cwd: fileURLToPath(new URL("..", import.meta.url)),
      env: {
        ...process.env,
        BSK_BRIDGE_URL: bridge.url,
        BSK_BRIDGE_TOKEN: "t".repeat(24),
      },
    },
  );
  assert.equal(JSON.parse(stdout).ok, true);
  assert.equal(bridge.calls.at(-1).body.command, "session list");
});
