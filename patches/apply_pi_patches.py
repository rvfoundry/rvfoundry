#!/usr/bin/env python3
"""Re-apply the pi-on-riscv64 patches to an installed pi package.

Usage: python3 apply_pi_patches.py [pi-package-root]

Default root: ~/node24/lib/node_modules/@earendil-works/pi-coding-agent
Safe to run twice (idempotent)."""
import sys, os

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/node24/lib/node_modules/@earendil-works/pi-coding-agent")
BUNDLE = os.path.join(ROOT, "dist/bundle")
CHUNK = os.path.join(BUNDLE, "chunks/chunk-OMWWHBTG.js")
OAC = os.path.join(BUNDLE, "chunks/openai-completions-ERMU2SS7.js")

def patch_file(path, old, new, label):
    src = open(path).read()
    n = src.count(old)
    if n == 0 and new in src:
        print(f"  {label}: already applied")
        return
    assert n == 1, f"{label}: expected 1 match, got {n}"
    open(path, "w").write(src.replace(old, new))
    print(f"  {label}: applied")

print("Patching pi bundle...")
patch_file(CHUNK,
    "(installedGlobalFetch===void 0?globalThis.fetch===originalGlobalFetch:globalThis.fetch===installedGlobalFetch)&&(undici.install?.(),installedGlobalFetch=globalThis.fetch)",
    "false&&(undici.install?.(),installedGlobalFetch=globalThis.fetch)",
    "A: block undici.install()")
patch_file(CHUNK,
    "module.exports={fetch:fetch2,Fetch,fetching,finalizeAndReportTiming}",
    "module.exports={fetch:(...a)=>{if(typeof globalThis.fetch===\"function\")return globalThis.fetch(...a);return fetch2(...a)},Fetch,fetching,finalizeAndReportTiming}",
    "B: undici fetch delegates to global fetch")
patch_file(OAC,
    "compat.requiresReasoningContentOnAssistantMessages&&model.reasoning&&assistantMsg.reasoning_content===void 0&&(assistantMsg.reasoning_content=\"\")",
    "compat.requiresReasoningContentOnAssistantMessages&&assistantMsg.reasoning_content===void 0&&(assistantMsg.reasoning_content=typeof nonEmptyThinkingBlocks!=\"undefined\"&&nonEmptyThinkingBlocks.length?nonEmptyThinkingBlocks.map((e)=>e.thinking).filter((e)=>typeof e===\"string\").join(\"\\n\"):\"\")",
    "C: echo reasoning_content for DeepSeek")
print("Done.")
