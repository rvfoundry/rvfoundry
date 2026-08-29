# BLAS-1 kernels (`kernels/blas1/`)

First landed kernels: **axpy** and **dot**, in two TUs each — scalar
reference and RVV implementation — plus an A/B driver.

## Layout

```
blas1.h           shared API
axpy_scalar.c     reference: y = fma(a, x, y)      — bit-exact target
axpy_rvv.c        RVV: vfmacc, VLEN-agnostic
dot_scalar.c      reference: sequential fma accumulation
dot_rvv.c         RVV: vfmacc + vfredusum (tree reduction)
driver.c          A/B driver — identical inputs, prints diffs + timings
```

## Build flags

- Scalar TU: `-O3 -std=c11 -march=rv64gc` (no vector extension)
- RVV TU:    `-O3 -std=c11 -march=rv64gcv`
- Binary:    `-static` (portable across qemu-user and boards)

Kernels are VLEN-agnostic — `vsetvlmax` probes the hardware vector length at
runtime, so one binary runs on VLEN 128 (SG2044), 256 (X60), 1024 (K3).

## Gate policy (important)

- **Elementwise kernels (axpy): bit-exact.** Scalar reference uses `fma()`
  so both sides are a single rounding (hardware FMA on riscv64) — the
  comparison is exact, `max_abs_diff == 0.0`.
- **Reductions (dot): tight relative tolerance (1e-12), not bit-exact.**
  The RVV side uses a tree reduction (`vfredusum`) while the reference is
  sequential — different summation order changes low bits. This is standard
  HPC practice (FFTW-style verification). The measured diff is recorded;
  nothing is hidden behind the tolerance.

## Running

```
python3 harness/run_kernel.py --runner qemu --vlen 256   # advisory
python3 harness/run_kernel.py --runner ssh --host k1 --board spacemit-x60  # truth
```

Results append to `kernel-factory/results/kernels.json` (gitignored).
