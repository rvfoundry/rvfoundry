# Kernel generators (`gen/`)

Generates RVV codelets parameterized by vector length and chip target.

## Approach (planned)

Three generator strategies, in order of preference:

1. **Intrinsic generators** — RVV C intrinsics generated from a kernel
   spec (VLEN, unroll factors, data types). Portable across compilers;
   the workhorse for GEMM/SpMV.
2. **Auto-vectorization probes** — GCC/LLVM auto-vec (`-O3 -march=rv64gcv`)
   on scalar kernels, with `vsetvli`/`vf*` accounting to find where the
   compiler already wins and where it stalls (gather, masks).
3. **Assembly microkernels** — hand-tuned asm only where intrinsics leave
   performance on the table (the OpenBLAS/BLIS model).

Every generated kernel is checked into `kernels/` along with its spec
(JSON sidecar: target, VLEN, unroll, gate results), so builds are
reproducible and reviewable.

## Target model

`target.py` parses `boards.json` and produces the compile flags for each
board. VLEN is explicit — the same kernel spec generates code for
VLEN 128, 256, and 1024.

## Status

Design + target model only. Generators land after the gate harness is proven.
