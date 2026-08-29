# Results (`results/`)

Gate results per board, appended as JSON rows. Machine-readable so the dev
site can render live tables.

Row shape (planned):

```json
{
  "board": "spacemit-x60",
  "kernel": "dgemm",
  "vlen_bits": 256,
  "speedup_vs_scalar": 1.7,
  "gate": "pass",
  "toolchain": "gcc-14.2 -O3 -march=rv64gcv",
  "date": "2026-08-29",
  "pinning": "8 threads, L2-aware"
}
```

Nothing here is committed — `.gitignore` excludes result files. The farm CI
aggregates them separately.
