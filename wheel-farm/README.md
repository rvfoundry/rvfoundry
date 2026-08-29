# Build Farm (Scope 2)

Build and publish riscv64 wheels + conda-forge/Bioconda recipes for the
scientific Python stack, with AI agents doing the triage.

## Why

- PyPI manylinux riscv64: policy exists, almost nobody builds wheels yet.
- conda-forge riscv64: live but young; Bioconda coverage on riscv64 ~ zero —
  the genomics blocker.
- Every package has the same failure taxonomy: missing dep, toolchain,
  test failure, upstream bug. Agents are excellent at this loop; the farm
  makes it systematic.

## Design

```
recipes/    target package registry (index.json) + per-package metadata
triage/     AI agent tooling — build-log classification + patch loop
ci/         qemu/board build harness (landing soon)
wheelhouse/ published wheels (gitignored)
```

## Recipe lifecycle

1. Pick a package from `recipes/index.json` (priority order).
2. Build for riscv64 (qemu-user first, real board for the final gate).
3. Run `triage/classify.py` on the log — record the failure class.
4. Patch recipe or upstream patch candidate; iterate.
5. Gate: wheel installs, `import`-tests pass, and (for conda) the recipe
   lints clean.
6. Publish to PyPI / conda-forge / GH release. Record in the index.

## Priority (MVP)

Build deps first (everything needs them): cython, meson-python, pybind11,
setuptools-rust.

Then core scientific: numpy, scipy, pandas, scikit-learn.

Then domain: Biopython, pysam, rdkit, openbabel-wheel.

## Status

Registry + triage scaffold. Build harness lands next.
