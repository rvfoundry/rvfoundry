# Kernel catalog (`kernels/`)

What the factory generates. One directory per kernel family; each checked-in
kernel ships with a JSON spec sidecar (target board, VLEN, unroll, gate
results).

## MVP targets

| Family | Kernel | Why it matters |
|--------|--------|----------------|
| GEMM | DGEMM / SGEMM | BLAS-3 core; HPL, QE, CP2K, R all hang off it |
| SpMV | CSR generic | AMG/ILU unstructured path (gather-bound — hard case) |
| SpMV | 5/7-point stencil | Structured grids — the proven 3-4x RISC-V win |
| FFT | radix-2 / radix-4 codelets | QE pw.x, GROMACS Ewald, FFTW gap |
| BLAS-1/2 | axpy, dot, gemv | Krylov inner loops; the OpenBLAS gemv NaN class lives here |
| Banded | band GEMM/trsv | Band-matrix solvers (OpenBLAS RVV band work, arXiv 2502.13839) |

## Rules

- A kernel is NOT done until both gates pass on a real board.
- Generic CSR SpMV is expected to be hard (gather-bound, short vectors).
  Record the measurement even when it's flat — that's the data the
  structure-aware path justifies itself against.
- Structure-aware kernels (stencil) are the headline win: ~3.6x over
  generic MatMult on X60-class boards (OpenSolvers, 2026).

## Status

axpy + dot landed with gate runner (`harness/run_kernel.py`). Generators and
the remaining catalog (DGEMM, stencil SpMV, FFT codelets) are next. Run the
gates with:

```
python3 harness/run_kernel.py --runner qemu --vlen 256     # advisory
python3 harness/run_kernel.py --runner ssh --host k1 --board spacemit-x60  # truth
```

