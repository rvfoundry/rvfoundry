"""Gate core: bit-exact correctness + NaN/Inf scan.

Runnable without a RISC-V board (scalar-vs-scalar self-test) so the
harness is provable before kernels land.
"""

from __future__ import annotations

import math
import random
import struct
import sys


def bit_exact(a: list[float], b: list[float]) -> tuple[bool, float]:
    """True if every element is bit-identical. Returns (ok, max_abs_diff)."""
    if len(a) != len(b):
        return False, float("inf")
    max_abs = 0.0
    for x, y in zip(a, b):
        if struct.pack("<d", x) != struct.pack("<d", y):
            return False, float("inf")
        d = abs(x - y)
        if d > max_abs:
            max_abs = d
    return True, max_abs


def scan_nan_inf(vals: list[float]) -> list[int]:
    """Return list of offending indices (NaN or Inf) — empty means clean."""
    return [i for i, v in enumerate(vals) if math.isnan(v) or math.isinf(v)]


def _edge_inputs() -> list[float]:
    return [
        0.0,
        -0.0,
        1.0,
        -1.0,
        sys.float_info.max,
        -sys.float_info.max,
        5e-324,  # min denormal
        -5e-324,
        1e-300,
        3.141592653589793,
    ]


def _self_test() -> None:
    random.seed(42)
    ref = [random.uniform(-1e6, 1e6) for _ in range(1000)]
    ok, diff = bit_exact(ref, list(ref))
    assert ok and diff == 0.0, "bit_exact failed on identical arrays"

    bad = list(ref)
    bad[10] = float("nan")
    bad[20] = float("inf")
    bad[21] = float("-inf")
    offenders = scan_nan_inf(bad)
    assert offenders == [10, 20, 21], f"scan missed: {offenders}"

    ok, _ = bit_exact(ref, [x + 1e-12 for x in ref])
    assert not ok, "bit_exact accepted a non-bit-identical array"

    edge = _edge_inputs()
    assert scan_nan_inf(edge) == [], "edge inputs must be finite"

    print("self-test OK: bit_exact + NaN/Inf scan behave as specified")


if __name__ == "__main__":
    _self_test()
