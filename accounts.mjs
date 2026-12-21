// accounts.mjs — read and validate the service registry.
//
// The registry is declarative on purpose: adding a third-party service means
// editing bsk-accounts.yml, never writing code. Everything that can be wrong in
// that file is caught here, at load, with the line number, so a typo fails the
// first call instead of a research run an hour later.
//
// Schema:
//   services:
//     <name>:
//       domains: [<host> ...]        # suffixes, matched on the URL host
//       mode: escalate|linked|anon
//       check:                        # optional; required for `escalate`
//         url: <url>
//         logged-out: [<marker> ...]  # case-insensitive substrings in title+text
//         account: <regex>            # optional, first capture group is the name

import { readFileSync } from "node:fs";

const MODES = new Set(["escalate", "linked", "anon"]);
const SERVICE_KEYS = new Set(["domains", "mode", "check"]);
const CHECK_KEYS = new Set(["url", "logged-out", "account"]);

/** Error raised when the registry file is unreadable or invalid. */
class RegistryError extends Error {}

/** Strip a trailing comment that is not inside quotes. */
function stripComment(line) {
  let quote = null;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (quote) {
      if (ch === quote) quote = null;
    } else if (ch === '"' || ch === "'") {
      quote = ch;
    } else if (ch === "#") {
      return line.slice(0, i);
    }
  }
  return line;
}

/** Parse one scalar or inline list value from the registry. */
function parseScalar(raw, file, lineNo) {
  const value = raw.trim();
  if (value === "") return "";
  if (value.startsWith("[") && value.endsWith("]")) {
    const inner = value.slice(1, -1).trim();
    if (!inner) return [];
    return inner.split(",").map((part) => parseScalar(part, file, lineNo));
  }
  if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) {
    const body = value.slice(1, -1);
    if (value.startsWith('"')) {
      try {
        return JSON.parse(value);
      } catch (err) {
        throw new RegistryError(
          `${file}:${lineNo}: invalid double-quoted string ${value}`,
          { cause: err },
        );
      }
    }
    return body.replace(/''/g, "'");
  }
  if (value === "true") return true;
  if (value === "false") return false;
  return value;
}

/**
 * Parse the YAML subset the registry needs: nested maps, inline lists and
 * scalars. Line numbers are tracked on every node so a validation error can
 * name the line that caused it.
 */
function parseYaml(text, file) {
  const root = { value: {}, line: 1, children: new Map() };
  const stack = [{ indent: -1, node: root }];
  const lines = text.split(/\r?\n/);

  for (let i = 0; i < lines.length; i++) {
    const lineNo = i + 1;
    const stripped = stripComment(lines[i]).replace(/\s+$/, "");
    if (!stripped.trim()) continue;
    const indent = stripped.length - stripped.trimStart().length;
    const content = stripped.trim();

    while (stack.length > 1 && indent <= stack[stack.length - 1].indent) stack.pop();
    const parent = stack[stack.length - 1].node;

    const m = /^([A-Za-z0-9_.-]+):\s*(.*)$/.exec(content);
    if (!m) {
      throw new RegistryError(`${file}:${lineNo}: expected "key: value", got ${JSON.stringify(content)}`);
    }
    const [, key, rest] = m;
    if (!parent.children) parent.children = new Map();
    if (parent.children.has(key)) {
      throw new RegistryError(`${file}:${lineNo}: duplicate key "${key}"`);
    }

    if (rest.trim() === "") {
      const child = { value: {}, line: lineNo, children: new Map() };
      parent.value[key] = child.value;
      parent.children.set(key, child);
      stack.push({ indent, node: child });
    } else {
      parent.value[key] = parseScalar(rest, file, lineNo);
      parent.children.set(key, { value: parent.value[key], line: lineNo, children: null });
    }
  }
  return root;
}

/** Follow a path of map keys and return its node, or null. */
function nodeAt(parsed, path) {
  let node = parsed;
  for (const key of path) {
    node = node.children.get(key);
    if (!node) return null;
  }
  return node;
}

/**
 * Load and validate the registry.
 *
 * @param {string} path
 * @returns {{ services: Map<string, {name: string, domains: string[], mode: string, check: object|null}> }}
 */
export function loadRegistry(path) {
  let text;
  try {
    text = readFileSync(path, "utf8");
  } catch (err) {
    throw new RegistryError(`cannot read ${path}: ${err.message}`, { cause: err });
  }
  const file = path;
  const parsed = parseYaml(text, file);
  const servicesNode = nodeAt(parsed, ["services"]);
  if (!servicesNode) throw new RegistryError(`${file}:1: missing top-level "services" map`);

  const services = new Map();
  for (const [name, node] of servicesNode.children) {
    /** Return the source line for one key in this service node. */
    const at = (key) => {
      const child = node.children.get(key);
      return child ? child.line : node.line;
    };
    for (const key of node.children.keys()) {
      if (!SERVICE_KEYS.has(key)) {
        throw new RegistryError(`${file}:${at(key)}: unknown key "${key}" in service "${name}" (allowed: ${[...SERVICE_KEYS].join(", ")})`);
      }
    }
    const raw = node.value;

    if (!Array.isArray(raw.domains) || raw.domains.length === 0) {
      throw new RegistryError(`${file}:${node.line}: service "${name}" needs a non-empty domains list`);
    }
    for (const domain of raw.domains) {
      if (typeof domain !== "string" || !/^[a-z0-9.-]+$/.test(domain)) {
        throw new RegistryError(`${file}:${at("domains")}: invalid domain ${JSON.stringify(domain)} in service "${name}"`);
      }
    }

    const mode = raw.mode;
    if (!MODES.has(mode)) {
      throw new RegistryError(`${file}:${at("mode")}: unknown mode ${JSON.stringify(mode)} (allowed: ${[...MODES].join(", ")})`);
    }

    let check = null;
    const checkNode = node.children.get("check");
    if (checkNode) {
      const c = checkNode.value;
      for (const key of checkNode.children.keys()) {
        if (!CHECK_KEYS.has(key)) {
          throw new RegistryError(`${file}:${checkNode.children.get(key).line}: unknown key "${key}" in check of "${name}"`);
        }
      }
      if (typeof c.url !== "string" || !/^https?:\/\//.test(c.url)) {
        throw new RegistryError(`${file}:${checkNode.line}: service "${name}" check needs an http(s) url`);
      }
      const markers = c["logged-out"];
      if (!Array.isArray(markers) || markers.length === 0) {
        throw new RegistryError(`${file}:${checkNode.line}: service "${name}" check needs a non-empty logged-out list`);
      }
      for (const marker of markers) {
        if (typeof marker !== "string" || !marker.trim()) {
          throw new RegistryError(`${file}:${checkNode.line}: empty logged-out marker in service "${name}"`);
        }
      }
      let account = null;
      if (c.account !== undefined) {
        try {
          account = new RegExp(String(c.account), "s");
        } catch (err) {
          throw new RegistryError(
            `${file}:${checkNode.children.get("account").line}: account pattern does not compile in service "${name}": ${err.message}`,
            { cause: err },
          );
        }
      }
      check = Object.freeze({ url: c.url, loggedOut: Object.freeze(markers.map((m) => m.toLowerCase())), account });
    }

    if (mode === "escalate" && !check) {
      throw new RegistryError(`${file}:${node.line}: service "${name}" is mode escalate but declares no check`);
    }

    services.set(
      name,
      Object.freeze({ name, domains: Object.freeze([...raw.domains]), mode, check }),
    );
  }

  if (services.size === 0) throw new RegistryError(`${file}: no services defined`);
  return { services };
}

/** Find the service whose domain suffix matches the URL host, longest first. */
export function serviceForHost(registry, url) {
  let host;
  try {
    host = new URL(url).hostname.toLowerCase();
  } catch {
    return null;
  }
  let best = null;
  let bestLen = -1;
  for (const service of registry.services.values()) {
    for (const domain of service.domains) {
      if ((host === domain || host.endsWith(`.${domain}`)) && domain.length > bestLen) {
        best = service;
        bestLen = domain.length;
      }
    }
  }
  return best;
}

export { RegistryError };
