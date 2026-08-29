# Recipes (`recipes/`)

Package registry for the riscv64 build farm. `index.json` is the source of
truth; CI validates it.

## Fields

- `name` — PyPI/conda package name
- `role` — build-dep | core | domain
- `status` — planned | building | built | blocked
- `priority` — 1 (build deps) → 3 (domain)
- `failure_class` — last recorded class from `triage/classify.py`, or null
- `notes` — patches, PRs, upstream links, BLAS backend decisions

## Rules

- Keep `index.json` valid JSON; CI enforces it.
- A package is `built` only after: wheel installs clean, import-test passes
  on target arch, and the result is published or release-uploaded.
- Never commit wheels. `wheelhouse/` is gitignored.
