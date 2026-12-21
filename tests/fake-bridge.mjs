// Fake bridge: a local HTTP server that speaks the proxy protocol, so client
// tests run without a browser, a daemon or a host.
import { createServer } from "node:http";

/** Start a local fake bridge and return its URL and recorded calls. */
export async function startFakeBridge(handlers = {}) {
  const calls = [];
  const server = createServer((req, res) => {
    let raw = "";
    req.on("data", (c) => (raw += c));
    req.on("end", () => {
      const body = raw ? JSON.parse(raw) : {};
      calls.push({ auth: req.headers.authorization, body });
      const handler = handlers[body.command] ?? (() => ({ ok: true, stdout: "" }));
      const reply = handler(body, calls.filter((c) => c.body.command === body.command).length);
      const payload = JSON.stringify(reply);
      res.writeHead(reply.__status ?? 200, {
        "Content-Type": "application/json",
        "Content-Length": Buffer.byteLength(payload),
        Connection: "close",
      });
      res.end(payload);
    });
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address();
  return {
    url: `http://127.0.0.1:${port}`,
    calls,
    close: () => new Promise((resolve) => server.close(resolve)),
  };
}
