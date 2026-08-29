// fetch-shim.js — replacement global fetch for RISC-V Node builds where
// undici is broken ("Response does not match the HTTP/1.1 protocol
// (Invalid header value char)"). Uses the working http/https modules.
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

function fetchImpl(url, opts = {}) {
  return new Promise((resolve, reject) => {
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
      const chunks = [];
      res.on("data", (c) => chunks.push(c));
      res.on("end", () => {
        try {
          let buf = Buffer.concat(chunks);
          const enc = (res.headers["content-encoding"] || "").toLowerCase();
          if (enc.includes("gzip")) buf = zlib.gunzipSync(buf);
          else if (enc.includes("deflate")) buf = zlib.inflateSync(buf);
          const status = res.statusCode || 0;
          const location = res.headers.location;
          const redir = opts._redir || 0;
          if (status >= 300 && status < 400 && location && (opts.redirect === undefined || opts.redirect === "follow") && redir < 20) {
            opts._redir = redir + 1;
            return resolve(fetchImpl(new URL(location, u).toString(), opts));
          }
          const h = new Headers(res.headers);
          const resp = {
            status,
            statusText: res.statusMessage || "",
            ok: status >= 200 && status < 300,
            headers: h,
            url: u.toString(),
            body: new ReadableStream({
              start(controller) {
                controller.enqueue(buf);
                controller.close();
              },
            }),
            async text() { return buf.toString("utf8"); },
            async json() { return JSON.parse(buf.toString("utf8")); },
            async arrayBuffer() { return buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength); },
            async clone() { return resp; },
          };
          resolve(resp);
        } catch (e) { reject(e); }
      });
    });
    req.on("error", reject);
    if (opts.signal) opts.signal.addEventListener("abort", () => req.destroy(new Error("Aborted")));
    if (opts.body) req.write(typeof opts.body === "string" ? opts.body : JSON.stringify(opts.body));
    req.end();
  });
}

globalThis.fetch = fetchImpl;
if (!globalThis.Headers) globalThis.Headers = Headers;
