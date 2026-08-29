# pi (coding agent) on RISC-V K1 — fix patches

`pi` (@earendil-works/pi-coding-agent) fails with "Connection error." on
riscv64 boards (bianbu_k1, Node 24 unofficial-builds). Three independent
root causes, all fixed:

## 1. Broken undici on riscv64 (transport)

Both Node's built-in undici and pi's **bundled** undici reject valid HTTP
responses with:

```
Response does not match the HTTP/1.1 protocol (Invalid header value char)
```

This is a riscv64 build bug (the native `http` module works fine). pi wires
its OpenAI SDK to the bundled undici, and also calls `undici.install()` to
replace the global fetch.

**Fix:** `kernel-factory/harness/fetch-shim.js` — a replacement global fetch
built on the working `http`/`https` modules (streaming SSE, Request-object
input, redirects, gzip). Load via `NODE_OPTIONS=--require=...`.

Then patch the installed bundle so pi keeps using it:

| Patch | File (inside `node_modules/@earendil-works/pi-coding-agent/dist/bundle/`) | Change |
|---|---|---|
| A | `chunks/chunk-OMWWHBTG.js` | `...globalThis.fetch===originalGlobalFetch:...)&&(undici.install?...` → `...false&&(undici.install?...` — stop pi from replacing the shim with broken undici |
| B | `chunks/chunk-OMWWHBTG.js` | `module.exports={fetch:fetch2,...}` → fetch delegates to `globalThis.fetch` when present |

## 2. DeepSeek requires reasoning_content echo

DeepSeek's thinking mode returns 400 on follow-up calls unless the previous
`reasoning_content` is passed back. pi sends `reasoning_content: ""` instead
of the stored thinking text.

**Fix (patch C):** `chunks/openai-completions-ERMU2SS7.js`:

```diff
-compat.requiresReasoningContentOnAssistantMessages&&model.reasoning&&assistantMsg.reasoning_content===void 0&&(assistantMsg.reasoning_content="")
+compat.requiresReasoningContentOnAssistantMessages&&assistantMsg.reasoning_content===void 0&&(assistantMsg.reasoning_content=typeof nonEmptyThinkingBlocks!="undefined"&&nonEmptyThinkingBlocks.length?nonEmptyThinkingBlocks.map((e)=>e.thinking).filter((e)=>typeof e==="string").join("\n"):"")
```

(The unminified equivalent in `node_modules/@earendil-works/pi-ai/dist/api/openai-completions.js` can be patched the same way; the bundle is what actually runs.)

## Re-applying

All patches live in `node_modules` — any `npm update`/reinstall of pi wipes
them. Re-apply with `python3 patches/apply_pi_patches.py` (to be written) or
by hand per the table above.

## Wrapper

`~/bin/pi`:

```sh
#!/bin/sh
export NODE_OPTIONS=--require=/home/bianbu/fetch-shim.js
exec /home/bianbu/node24/bin/node /home/bianbu/node24/lib/node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js "$@"
```

Requires Node >= 22 (pi engines): `~/node24` = Node v24.20.0 linux-riscv64
from unofficial-builds.nodejs.org.
