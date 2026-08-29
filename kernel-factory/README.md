# Kernel Factory (Scope 1)

Auto-generate, tune, and verify RVV kernels for HPC and scientific software.

## Why

RISC-V has no vendor-grade BLAS/FFTW. OpenBLAS RVV kernels ship correctness
bugs (the NaN class that breaks production DFT runs); BLIS RVV microkernels
exist but are barely maintained; FFTW RISC-V support is still "under active
development." Nobody tunes per-chip. The Kernel Factory makes that a
mechanical process with hard gates.

## Design

```
gen/       kernel generators — RVV codelets parameterized by VLEN
harness/   gate runner — correctness + performance gates on real boards
kernels/   kernel catalog (what we generate)
boards/    board registry (VLEN, march, cores per chip)
results/   measured gate results per board
```

## Gates (both mandatory, no exceptions)

1. **Correctness gate** — bit-exact vs scalar reference (`max_abs = 0`),
   plus NaN/Inf scan over randomized + edge-case inputs.
2. **Performance gate** — measured speedup vs scalar baseline on a real
   board. Simulator numbers are advisory only; boards are truth.

## Target kernels (MVP)

- GEMM: DGEMM / SGEMM microkernels
- SpMV: CSR generic, structure-aware stencil (5-point, 7-point)
- FFT: radix-2 / radix-4 codelets
- BLAS-1/2: axpy, dot, gemv
- Banded kernels (OpenBLAS band-matrix class)

## Board registry

See `boards.json`. VLEN is a first-class input: the same kernel source must
target VLEN 128 (SG2044), 256 (X60), and 1024 (K3).

## Status

Scaffolding. `gen/target.py` models boards/targets; `harness/gates.py` is the
runnable gate core. Generators and RVV codelets are next.
