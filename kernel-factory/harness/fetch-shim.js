// fetch-shim.js — replacement global fetch for RISC-V Node builds where
// undici is broken ("Response does not match the HTTP/1.1 protocol
// (Invalid header value char)"). Uses the working http/https modules.
// Supports true streaming (SSE) — resolves on response headers, body
// chunks enqueue as they arrive.
//
// Load with: NODE_OPTIONS=--require=/home/bianbu/fetch-shim.js
const http = require("http");
const https = require("https");
const zlib = require("zlib");

class Headers {
  constructor(init) {
    this._m = new Map();
    if (init) {
      if (typeof init.forEach === "function") {
        init.forEach((v, k) => this._m.set(String(k).toLowerCase(), String(v)));
      } else {
        for (const [k, v] of Object.entries(init)) this._m.set(String(k).toLowerCase(), String(v));
      }
    }
  }
  get(k) { return this._m.get(String(k).toLowerCase()) ?? null; }
  has(k) { return this._m.has(String(k).toLowerCase()); }
  set(k, v) { this._m.set(String(k).toLowerCase(), String(v)); }
  forEach(fn) { this._m.forEach((v, k) => fn(v, k, this)); }
  entries() { return this._m.entries(); }
}

async function readAll(stream) {
  const reader = stream.getReader();
  const chunks = [];
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
  }
  return Buffer.concat(chunks);
}

function fetchImpl(url, opts = {}) {
  return new Promise((resolve, reject) => {
    if (url && typeof url === "object") {
      // undici fetch accepts Request-like objects: unwrap to url + init
      if (typeof url.url === "string") {
        opts = { ...opts, method: opts.method || url.method || "GET", headers: opts.headers || url.headers, body: opts.body !== undefined ? opts.body : url.body };
        url = url.url;
      } else {
        return reject(new TypeError("unsupported fetch input"));
      }
    }
    let u;
    try { u = new URL(url); } catch (e) { return reject(e); }
    const mod = u.protocol === "https:" ? https : http;
    const headers = {};
    if (opts.headers) {
      if (typeof opts.headers.forEach === "function") opts.headers.forEach((v, k) => { headers[String(k).toLowerCase()] = v; });
      else for (const [k, v] of Object.entries(opts.headers)) headers[String(k).toLowerCase()] = v;
    }
    if (!headers["accept-encoding"]) headers["accept-encoding"] = "identity";
    if (!headers["user-agent"]) headers["user-agent"] = "rvfoundry-fetch-shim";
    if (opts.signal && opts.signal.aborted) return reject(new Error("Aborted"));
    const req = mod.request(u, {
      method: opts.method || "GET",
      headers,
    }, (res) => {
      const status = res.statusCode || 0;
      const location = res.headers.location;
      const redir = opts._redir || 0;
      if (status >= 300 && status < 400 && location && (opts.redirect === undefined || opts.redirect === "follow") && redir < 20) {
        res.resume(); // drain
        opts._redir = redir + 1;
        return resolve(fetchImpl(new URL(location, u).toString(), opts));
      }
      const h = new Headers(res.headers);
      const enc = (res.headers["content-encoding"] || "").toLowerCase();
      const src = enc.includes("gzip") ? res.pipe(zlib.createGunzip())
               : enc.includes("deflate") ? res.pipe(zlib.createInflate())
               : res;

      let controller;
      const body = new ReadableStream({
        start(c) { controller = c; },
        cancel() { req.destroy(); },
      });
      src.on("data", (c) => { try { controller.enqueue(c); } catch (e) {} });
      src.on("end", () => { try { controller.close(); } catch (e) {} });
      src.on("error", (e) => { try { controller.error(e); } catch (_) {} });

      const resp = {
        status,
        statusText: res.statusMessage || "",
        ok: status >= 200 && status < 300,
        headers: h,
        url: u.toString(),
        body,
        async text() { return (await readAll(body)).toString("utf8"); },
        async json() { return JSON.parse((await readAll(body)).toString("utf8")); },
        async arrayBuffer() { const b = await readAll(body); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); },
        async clone() { return resp; },
      };
      resolve(resp);
    });

    if (opts.signal) opts.signal.addEventListener("abort", () => req.destroy(new Error("Aborted")));
    if (opts.body) req.write(typeof opts.body === "string" ? opts.body : JSON.stringify(opts.body));
    req.end();
  });
}

globalThis.fetch = fetchImpl;
if (!globalThis.Headers) globalThis.Headers = Headers;
