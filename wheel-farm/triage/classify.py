"""Build-log failure classifier for the wheel farm.

Usage: python3 triage/classify.py <build.log>

Prints the failure class (see taxonomy in triage/README.md) with evidence
lines. Heuristic keyword matching — good enough to route an agent, not a
replacement for reading the log.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RULES: list[tuple[str, list[str]]] = [
    ("missing-dep", [
        r"Could not find (library|header|dependency|package)",
        r"error: .*No such file or directory",
        r"ModuleNotFoundError",
        r"ImportError: No module named",
        r"Could not find .{0,40}(library|header|dependency)",
        r"ERROR: .* is not a valid wheel",
        r"ERROR: Could not find a version",
    ]),
    ("toolchain", [
        r"unsupported option",
        r"unrecognized command-line option",
        r"error: .*instruction set",
        r"bad value .* for .*-march",
        r"fatal error: .* not found",
        r"undefined reference",
        r"Error: .*ABI",
    ]),
    ("test-failure", [
        r"FAILED \(",
        r"assertion failed",
        r"AssertionError",
        r"!= .* expected",
        r"TestFailed",
        r"nan",
        r"NaN",
    ]),
    ("upstream-bug", [
        r"Segmentation fault",
        r"illegal instruction",
        r"SIGILL",
        r"Endian",
        r"endian",
        r"Architecture.*not supported",
        r"unsupported platform",
    ]),
    ("infra", [
        r"Connection timed out",
        r"Could not resolve host",
        r"No space left on device",
        r"Killed$",
        r"Permission denied",
        r"network",
        r"quota",
    ]),
]


def classify(text: str) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    seen: set[str] = set()
    for cls, patterns in RULES:
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE | re.MULTILINE)
            if m:
                line = text.count("\n", 0, m.start()) + 1
                evidence = m.group(0).strip()[:160]
                key = f"{cls}:{line}"
                if key in seen:
                    continue
                seen.add(key)
                hits.append((cls, f"line {line}: {evidence}"))
    return hits


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    text = Path(sys.argv[1]).read_text(errors="replace")
    hits = classify(text)
    if not hits:
        print("class: unknown")
        return 1
    for cls, ev in hits:
        print(f"class: {cls}  |  {ev}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
