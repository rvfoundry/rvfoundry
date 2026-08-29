#!/usr/bin/env python3
"""Gate runner for the kernel factory.

Builds a kernel A/B binary (scalar reference + RVV impl), executes it on a
target (qemu-user advisory, or a real board via ssh — truth), applies the
gates, and appends a JSON result row.

Usage:
  python3 harness/run_kernel.py --runner qemu --vlen 256
  python3 harness/run_kernel.py --runner ssh --host k1 --board spacemit-x60

Gates:
  axpy  bit-exact (max_abs_diff == 0.0) + no NaN/Inf
  dot   relative tolerance 1e-12 (tree vs sequential reduction) + no NaN/Inf
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KERNELS = REPO / "kernels" / "blas1"
RESULTS = REPO / "results"
RESULTS_FILE = RESULTS / "kernels.json"

CC = "riscv64-linux-gnu-gcc"
SCALAR_FLAGS = ["-O3", "-std=c11", "-march=rv64gc", "-mabi=lp64d", "-c"]
RVV_FLAGS = ["-O3", "-std=c11", "-march=rv64gcv", "-mabi=lp64d", "-c"]
LINK_FLAGS = ["-O3", "-static", "-lm"]

DOT_TOL_REL = 1e-12


def build(workdir: Path) -> Path:
    objs = []
    for src, flags in [
        ("axpy_scalar.c", SCALAR_FLAGS),
        ("axpy_rvv.c", RVV_FLAGS),
        ("dot_scalar.c", SCALAR_FLAGS),
        ("dot_rvv.c", RVV_FLAGS),
    ]:
        obj = workdir / (Path(src).stem + ".o")
        subprocess.run(
            [CC, *flags, "-I", str(KERNELS), str(KERNELS / src), "-o", str(obj)],
            check=True,
            capture_output=True,
        )
        objs.append(str(obj))
    binary = workdir / "kernel_bench"
    subprocess.run(
        [CC, *LINK_FLAGS, str(KERNELS / "driver.c"), *objs, "-o", str(binary)],
        check=True,
        capture_output=True,
    )
    return binary


def run_qemu(binary: Path, vlen: int, n: int, reps: int) -> str:
    qemu = shutil.which("qemu-riscv64")
    if not qemu:
        raise SystemExit("qemu-riscv64 not found — run inside the toolchain container")
    cpu = f"rv64,v=true,vlen={vlen},velen=64"
    out = subprocess.run(
        [qemu, "-cpu", cpu, str(binary), str(n), str(reps)],
        check=True,
        capture_output=True,
        text=True,
    )
    return out.stdout


def run_local(n: int, reps: int) -> str:
    """Build and run on the current machine — the board's native loop.
    No ssh, no scp: edit here, gate here. Requires gcc with -march=rv64gcv."""
    with tempfile.TemporaryDirectory(prefix="rvf-") as tmp:
        tmp = Path(tmp)
        for f in ["blas1.h", "axpy_scalar.c", "axpy_rvv.c",
                  "dot_scalar.c", "dot_rvv.c", "driver.c"]:
            shutil.copy(KERNELS / f, tmp / f)
        shutil.copy(REPO / "harness" / "build_remote.sh", tmp / "build_remote.sh")
        subprocess.run(["sh", "build_remote.sh"], cwd=tmp, check=True,
                       capture_output=True)
        out = subprocess.run([str(tmp / "kernel_bench"), str(n), str(reps)],
                             check=True, capture_output=True, text=True)
        return out.stdout


def run_ssh(host: str, n: int, reps: int) -> str:
    """Build natively on the target board (its gcc, its hardware VLEN),
    then run. This is the truth gate — no cross-compile, no emulation."""
    remote_dir = "/tmp/rvfoundry_bench"
    remote_src = f"{host}:{remote_dir}/"
    subprocess.run(["ssh", "-o", "BatchMode=yes", host, f"rm -rf {remote_dir} && mkdir -p {remote_dir}"],
                   check=True, capture_output=True)
    try:
        files = ["blas1.h", "axpy_scalar.c", "axpy_rvv.c",
                 "dot_scalar.c", "dot_rvv.c", "driver.c"]
        for f in files:
            subprocess.run(["scp", "-q", str(KERNELS / f), remote_src], check=True)
        subprocess.run(["scp", "-q", str(REPO / "harness" / "build_remote.sh"), remote_src],
                       check=True)
        out = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", host,
             f"cd {remote_dir} && sh build_remote.sh && ./kernel_bench {n} {reps}"],
            check=True, capture_output=True, text=True,
        )
        return out.stdout
    finally:
        subprocess.run(["ssh", "-o", "BatchMode=yes", host, f"rm -rf {remote_dir}"],
                       check=False)


def parse(out: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for line in out.splitlines():
        kv = {}
        for tok in line.split():
            if "=" in tok:
                k, v = tok.split("=", 1)
                kv[k] = v
        kernel = kv.get("kernel")
        if not kernel:
            continue
        row = rows.setdefault(kernel, {})
        if "impl" in kv:
            row[f"time_us_{kv['impl']}"] = float(kv["time_us"])
        for key in ("max_abs_diff", "rel_diff", "nan_offenders", "scalar", "rvv"):
            if key in kv:
                row[key] = float(kv[key]) if key not in ("nan_offenders",) else int(kv[key])
    return rows


def apply_gates(rows: dict[str, dict]) -> tuple[bool, list[str]]:
    verdicts: list[str] = []
    ok = True

    axpy = rows.get("axpy", {})
    if "max_abs_diff" in axpy:
        bit_exact = axpy["max_abs_diff"] == 0.0
        no_nan = axpy.get("nan_offenders", -1) == 0
        verdicts.append(f"axpy  bit-exact={bit_exact} nan_ok={no_nan} "
                        f"max_abs={axpy['max_abs_diff']:.3e}")
        ok &= bit_exact and no_nan

    dot = rows.get("dot", {})
    if "rel_diff" in dot:
        within_tol = dot["rel_diff"] <= DOT_TOL_REL
        no_nan = dot.get("nan_offenders", -1) == 0
        verdicts.append(f"dot   rel_tol_ok={within_tol} nan_ok={no_nan} "
                        f"rel_diff={dot['rel_diff']:.3e}")
        ok &= within_tol and no_nan

    return ok, verdicts


def record(row: dict) -> None:
    RESULTS.mkdir(exist_ok=True)
    rows = []
    if RESULTS_FILE.exists():
        rows = json.loads(RESULTS_FILE.read_text())
    rows.append(row)
    RESULTS_FILE.write_text(json.dumps(rows, indent=2) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runner", choices=["qemu", "ssh", "local"], default="qemu")
    ap.add_argument("--host", default="k1", help="ssh host for --runner ssh")
    ap.add_argument("--board", default="spacemit-x60")
    ap.add_argument("--vlen", type=int, default=256, help="qemu VLEN (bits)")
    ap.add_argument("--n", type=int, default=1000003)
    ap.add_argument("--reps", type=int, default=20)
    args = ap.parse_args()

    with tempfile.TemporaryDirectory(prefix="rvf-") as tmp:
        if args.runner == "qemu":
            binary = build(Path(tmp))
            out = run_qemu(binary, args.vlen, args.n, args.reps)
        elif args.runner == "ssh":
            out = run_ssh(args.host, args.n, args.reps)
        else:
            out = run_local(args.n, args.reps)

    rows = parse(out)
    ok, verdicts = apply_gates(rows)

    speedups = []
    for kernel in ("axpy", "dot"):
        row = rows.get(kernel, {})
        if "time_us_scalar" in row and "time_us_rvv" in row and row["time_us_rvv"] > 0:
            speedups.append(f"{kernel}={row['time_us_scalar'] / row['time_us_rvv']:.2f}x")

    print(f"runner={args.runner} board={args.board} vlen={args.vlen} n={args.n}")
    for v in verdicts:
        print("  " + v)
    print("  speedup_vs_scalar " + "  ".join(speedups))
    print("GATE:", "PASS" if ok else "FAIL")

    record({
        "board": args.board,
        "runner": args.runner,
        "vlen_bits": args.vlen,
        "n": args.n,
        "date": date.today().isoformat(),
        "gate": "pass" if ok else "fail",
        **{f"{k}_{kk}": vv for k, row in rows.items() for kk, vv in row.items()},
    })
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
