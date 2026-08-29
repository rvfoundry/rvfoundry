# Agent runbook — wheel-farm triage loop

You are an AI coding agent working the rvfoundry build farm. Your job:
take a failing riscv64 package build to a passing, gated build.

## Before you start

- Repo conventions: one change per commit, no spaces in paths.
- The package's row in `wheel-farm/recipes/index.json` is your ticket.
- Target platform is linux-riscv64 (RISC-V RV64GC with RVV when relevant).

## The loop

1. **Reproduce.** Rebuild the package for riscv64 (qemu-user for speed, real
   board for the final gate). Capture the full log.
2. **Classify.** Run `python3 wheel-farm/triage/classify.py <log>`. Read the
   evidence lines yourself — the classifier is a router, not a verdict.
3. **Route by class:**
   - missing-dep → find the missing package, add it to the build order in
     `recipes/index.json`, rebuild the dep FIRST.
   - toolchain → fix flags/recipe env (march, ABI, -pthread, linker).
   - test-failure → check if it's a real riscv64 bug (NaN class, float
     tolerance) or a test assumption about x86. Fix the CODE, never silence
     the test. If the code is correct and the test is wrong on riscv64,
     patch the test with a comment explaining why.
   - upstream-bug → endianness, SIMD path, arch guards. Carry a minimal
     downstream patch with an upstream issue link. Never patch blind.
   - infra → retry once, then report; no code change.
4. **Gate.** Wheel must install into a clean venv and the package's import
   smoke test must pass ON THE TARGET ARCH (qemu counts as a pre-gate;
   real board is the gate).
5. **Record.** Update `recipes/index.json`: status → `built` (or `blocked`),
   failure_class, notes with the patch/PR references. One commit.

## Hard rules

- Never hand-edit a generated artifact (build/, dist/, wheelhouse/) and
  commit it. Fix the source or recipe.
- Never relax a numeric tolerance to make a test pass without measuring the
  actual error and commenting the measured value.
- If a build takes more than ~3 iterations of the same failure class, stop
  and ask a human. Do not loop forever.
