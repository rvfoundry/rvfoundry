# pi (coding agent) on RISC-V K1 — required fixes

`pi` (@earendil-works/pi-coding-agent) fails with "Connection error." on
riscv64 boards. Two independent issues, two fixes:

## 1. Transport: broken undici fetch on riscv64 — NO PATCH NEEDED

Node 24 riscv64 builds (and pi's **bundled** undici) default to the llhttp
**SIMD WASM** parser, which misparses valid HTTP/1.1 responses on riscv64
("Invalid header value char"). The non-SIMD parser works.

**Fix (env var, no code change):**

```sh
export UNDICI_NO_WASM_SIMD=1
```

The `~/bin/pi` wrapper on the board already sets this. Applies to any
Node-based tool on riscv64 (dsh etc.).

## 2. DeepSeek protocol: `reasoning_content` echo — PATCH REQUIRED

DeepSeek thinking mode requires the assistant's previous thinking text to be
sent back as `reasoning_content` on the next request. pi sends `""` → API
returns 400 → "Connection error." on every follow-up / tool call.

**Patch** (one line, applied to the installed bundle):

File: `dist/bundle/chunks/openai-completions-ERMU2SS7.js` (pi 0.84.4; filename
may change between releases — locate `requiresReasoningContentOnAssistantMessages`)

Replace:

```js
compat.requiresReasoningContentOnAssistantMessages&&model.reasoning&&assistantMsg.reasoning_content===void 0&&(assistantMsg.reasoning_content="")
```

with:

```js
compat.requiresReasoningContentOnAssistantMessages&&assistantMsg.reasoning_content===void 0&&(assistantMsg.reasoning_content=typeof nonEmptyThinkingBlocks!="undefined"&&nonEmptyThinkingBlocks.length?nonEmptyThinkingBlocks.map((e)=>e.thinking).filter((e)=>typeof e==="string").join("\n"):"")
```

Apply idempotently: `python3 patches/apply_pi_patches.py` (run on the board).

## Repro

```
UNDICI_NO_WASM_SIMD=1 pi -p "list files in this directory, then answer yes"
# -> lists files, answers Yes.  (before fix: first call OK, follow-up "Connection error.")
```

## Notes

- Patches live in node_modules (bundle chunks) — re-apply after any `pi` upgrade.
- The fetch-shim (`kernel-factory/harness/fetch-shim.js`) is no longer needed
  for pi; it remains as a fallback if the non-SIMD parser is ever removed.
