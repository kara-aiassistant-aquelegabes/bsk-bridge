// bsk-client.mjs — calling side of the bsk bridge.
//
// Talks to the proxy that runs on the host owning the browser. It knows nothing
// about where that host is: BSK_BRIDGE_URL and BSK_BRIDGE_TOKEN decide, and both
// are required, so a missing configuration fails loudly instead of quietly
// reaching a default address that belongs to somebody else's deployment.
//
// Usage as a module:
//   import { exec } from "./bsk-client.mjs";
//   const out = await exec("session list");
//
// Usage as a CLI:
//   node bsk-client.mjs <command> [key=value ...]

import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

// Kept in step with ALLOWED_COMMANDS in bsk_bridge/commands.py. A command
// missing here fails before the request leaves this process, which is a second
// wall in front of the proxy's own allowlist, not a replacement for it.
export const ALLOWED_COMMANDS = Object.freeze([
  "doctor",
  "status",
  "version",
  "browsers",
  "logs",
  "tabs",
  "tab borrow",
  "tab return",
  "session start",
  "session stop",
  "session list",
  "open",
  "navigate",
  "sync",
  "observe",
  "screenshot",
  "close",
  "close session",
  "click",
  "fill",
  "press",
  "wheel",
  "read",
  "extract discover",
  "extract table",
  "dialog status",
  "dialog accept",
  "dialog dismiss",
  "operation await",
  "operation cancel",
  "debug start",
  "debug requests",
  "debug request",
  "debug stop",
]);

/** Return the configured bridge URL without a trailing slash. */
function bridgeUrl() {
  const url = process.env.BSK_BRIDGE_URL;
  if (!url) {
    throw new Error("BSK_BRIDGE_URL is not set: point it at the bridge host, e.g. http://host:5280");
  }
  return url.replace(/\/+$/, "");
}

/** Return the bearer token from the environment or the token file. */
function token() {
  const inline = process.env.BSK_BRIDGE_TOKEN;
  if (inline && inline.length >= 16) return inline;
  const file = process.env.BSK_TOKEN_FILE;
  if (file) {
    const value = readFileSync(resolve(file), "utf8").trim();
    if (value.length >= 16) return value;
    throw new Error(`BSK_TOKEN_FILE ${file} holds no usable token`);
  }
  throw new Error("no token: set BSK_BRIDGE_TOKEN or BSK_TOKEN_FILE");
}

/**
 * Send one allowlisted command to the bridge.
 *
 * Returns the proxy payload. A bsk failure comes back as `{ ok: false, error }`
 * rather than an exception, because "the browser refused this page" is an
 * answer the caller must be able to read; only a transport failure or a refused
 * command throws.
 */
export async function exec(command, extra = {}) {
  if (!ALLOWED_COMMANDS.includes(command)) {
    throw new Error(`not an allowed command: ${command}`);
  }
  const url = bridgeUrl();
  const auth = token();
  const resp = await fetch(url, {
    method: "POST",
    headers: { Authorization: `Bearer ${auth}`, "Content-Type": "application/json" },
    body: JSON.stringify({ command, ...extra }),
  });
  const reply = await resp.json().catch(() => null);
  if (!reply) {
    throw new Error(`bridge returned HTTP ${resp.status} without JSON`);
  }
  if (!resp.ok) {
    throw new Error(`bridge refused the call [${resp.status}]: ${reply.error ?? "no reason given"}`);
  }
  return reply;
}

/**
 * Read the structured error bsk emits when a command was called with --json.
 *
 * The proxy passes bskError through when it can parse stdout, and keeps the
 * raw stdout for older proxies and for callers that parse it themselves.
 */
export function bskError(reply) {
  if (!reply || typeof reply !== "object") return null;
  if (reply.bskError && typeof reply.bskError === "object") return reply.bskError;
  if (typeof reply.stdout === "string") {
    try {
      const parsed = JSON.parse(reply.stdout);
      if (
        parsed &&
        typeof parsed === "object" &&
        typeof parsed.code === "string" &&
        typeof parsed.message === "string"
      ) {
        return parsed;
      }
    } catch {
      // Human text is not a structured error.
    }
  }
  return null;
}

/**
 * Normalise a failed reply into the fields a caller decides on.
 *
 * Returns null for a successful reply. effect_state and dispatched are
 * preserved when present: an action whose effect is unknown must not be
 * repeated just because the transport captured it.
 */
export function failure(reply) {
  if (!reply || reply.ok) return null;
  const parsed = bskError(reply);
  if (!parsed) {
    return {
      code: reply.errorCode ?? null,
      message: reply.message ?? reply.error ?? null,
      hint: reply.hint ?? null,
      details: reply.details ?? null,
      effectState: reply.effectState ?? null,
      dispatched: reply.dispatched ?? null,
    };
  }
  const data = parsed.data && typeof parsed.data === "object" ? parsed.data : null;
  return {
    code: parsed.code,
    message: parsed.message,
    hint: parsed.hint ?? reply.hint ?? null,
    details: parsed.data ?? reply.details ?? null,
    effectState: reply.effectState ?? data?.effect_state ?? null,
    dispatched: reply.dispatched ?? data?.dispatched ?? null,
  };
}

/** GET /health: reachability without spending a bsk call. */
export async function health() {
  const resp = await fetch(`${bridgeUrl()}/health`, { headers: { Connection: "close" } });
  return resp.json();
}

const invokedDirectly =
  process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url;

if (invokedDirectly) {
  const tokens = process.argv.slice(2);
  if (!tokens.length || tokens[0] === "--help" || tokens[0] === "-h") {
    console.log("usage: node bsk-client.mjs <command> [key=value ...]");
    console.log("commands: " + ALLOWED_COMMANDS.join(", "));
    console.log("env: BSK_BRIDGE_URL (required), BSK_BRIDGE_TOKEN or BSK_TOKEN_FILE");
    process.exit(tokens.length ? 0 : 2);
  }
  // A command name is one or more words without '='; everything after the
  // first key=value pair is an argument, so `session list json=1` works.
  const split = tokens.findIndex((token) => token.includes("="));
  const command = tokens.slice(0, split === -1 ? tokens.length : split).join(" ");
  const rest = split === -1 ? [] : tokens.slice(split);
  const extra = {};
  for (const pair of rest) {
    const at = pair.indexOf("=");
    if (at === -1) {
      console.error(`malformed argument, expected key=value: ${pair}`);
      process.exit(2);
    }
    extra[pair.slice(0, at)] = pair.slice(at + 1);
  }
  exec(command, extra)
    .then((out) => {
      console.log(JSON.stringify(out, null, 2));
      process.exit(out.ok ? 0 : 1);
    })
    .catch((err) => {
      console.error(err.message);
      process.exit(1);
    });
}
