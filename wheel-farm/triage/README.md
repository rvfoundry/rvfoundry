# Triage (`triage/`)

AI-agent tooling for the build-farm failure loop. The goal: classify every
failure, produce a patch candidate, and never hand-patch blind.

## Failure taxonomy

| Class | Meaning | Agent action |
|-------|---------|--------------|
| missing-dep | build needs a package/header not yet built for riscv64 | build dep first, record ordering |
| toolchain | compiler/flag/ABI issue (bad -march, missing -pthread) | patch flags or recipe build env |
| test-failure | compiles but tests fail on riscv64 (often NaN-class or float tolerance) | fix kernel/BLAS backend or relax test correctly |
| upstream-bug | code is wrong on riscv64 (endianness, SIMD path, arch guard) | patch upstream or carry a downstream patch |
| infra | network/CI/disk/quota | retry, no code change |

## Agent loop

1. `python3 triage/classify.py <build.log>` → failure class + evidence lines.
2. Read `prompts/agent-runbook.md` for the full procedure.
3. Make ONE change per commit, per AGENTS.md.
4. Rebuild; on success, update `recipes/index.json` (status, failure_class).

## Status

Classifier scaffold + runbook. Log parsers for common backends (pip, conda,
meson) land next.
