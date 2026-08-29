# rvfoundry

Automated RVV kernel generation + riscv64 build farm for HPC and scientific software.

Two programs, one goal: make RISC-V a first-class HPC platform by filling the
gaps that vendor toolchains never will.

## Scope 1 — Kernel Factory (`kernel-factory/`)

Auto-generate, tune, and verify RVV kernels (GEMM, SpMV, FFT, BLAS-1/2) per
chip, per vector length. Every kernel must pass two gates before it ships:

- **Correctness**: bit-exact against a scalar reference (max_abs = 0), NaN/Inf scan
- **Performance**: measured speedup vs scalar baseline on real boards, not simulators

Board registry tracks VLEN per chip (SG2044: 128, X60: 256, K3: 1024) so the
same kernel source targets every vector width.

## Scope 2 — Build Farm (`wheel-farm/`)

Build and publish riscv64 wheels + conda-forge/Bioconda recipes for the
scientific Python stack. AI agents triage build failures, patch recipes, and
run import-tests before anything ships.

## Status

Scaffolding. The harness, generators, and recipe registry are being built out
now. See the [dev site](https://rvfoundry.github.io/rvfoundry/) for the
roadmap.

## Layout

```
kernel-factory/   Scope 1: RVV kernel generation + gates
wheel-farm/       Scope 2: riscv64 wheel + recipe build farm
docs/             Dev website (GitHub Pages)
```

## License

MIT. See [LICENSE](LICENSE).
