#!/usr/bin/env python3
"""Apply the pi-on-riscv64 DeepSeek reasoning_content patch to an installed pi.

Usage: python3 apply_pi_patches.py [pi-package-root]

Default root: ~/node24/lib/node_modules/@earendil-works/pi-coding-agent

Transport fix (UNDICI_NO_WASM_SIMD=1) needs no patch — set the env var.

See README.md in this directory for details.
"""
import glob
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/node24/lib/node_modules/@earendil-works/pi-coding-agent")

OLD = ('compat.requiresReasoningContentOnAssistantMessages&&model.reasoning&&'
       'assistantMsg.reasoning_content===void 0&&(assistantMsg.reasoning_content="")')
NEW = ('compat.requiresReasoningContentOnAssistantMessages&&'
       'assistantMsg.reasoning_content===void 0&&(assistantMsg.reasoning_content='
       'typeof nonEmptyThinkingBlocks!="undefined"&&nonEmptyThinkingBlocks.length?'
       'nonEmptyThinkingBlocks.map((e)=>e.thinking).filter((e)=>typeof e==="string")'
       '.join("\\n"):"")')


def main():
    candidates = glob.glob(os.path.join(ROOT, "dist/bundle/chunks/openai-completions-*.js"))
    applied = False
    for path in candidates:
        src = open(path).read()
        if OLD in src:
            open(path, "w").write(src.replace(OLD, NEW, 1))
            print(f"patched: {path}")
            applied = True
        elif NEW in src:
            print(f"already patched: {path}")
            applied = True
        else:
            print(f"no match (version drift?): {path}")
    if not applied:
        sys.exit(1)


if __name__ == "__main__":
    main()
