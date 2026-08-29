"""Board/target model for the kernel factory.

Parses boards.json and produces compile flags per board.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

BOARDS_FILE = Path(__file__).resolve().parent.parent / "boards.json"


@dataclass(frozen=True)
class Board:
    id: str
    vendor: str
    chip: str
    cores: int
    freq_ghz: float
    rvv_version: str
    vlen_bits: int
    march: str
    board_class: str
    notes: str = ""

    @property
    def zvl_flag(self) -> str:
        """Explicit VLEN flag for -march when the toolchain supports it."""
        return f"zvl{self.vlen_bits}b"


def load_boards(path: Path = BOARDS_FILE) -> list[Board]:
    data = json.loads(path.read_text())
    boards = []
    for b in data["boards"]:
        kwargs = {("board_class" if k == "class" else k): v for k, v in b.items()}
        boards.append(Board(**kwargs))
    return boards


def find_board(board_id: str, path: Path = BOARDS_FILE) -> Board:
    for b in load_boards(path):
        if b.id == board_id:
            return b
    raise KeyError(f"unknown board: {board_id}")


def compile_flags(board: Board, opt: str = "-O3") -> list[str]:
    """Suggested flags for building kernels for this board."""
    return [opt, f"-march={board.march}", "-mabi=lp64d"]


if __name__ == "__main__":
    import sys

    boards = load_boards()
    print(f"{len(boards)} boards in registry")
    for b in boards:
        print(f"  {b.id:<20} VLEN={b.vlen_bits:>4}  march={b.march}")
    if len(sys.argv) > 1:
        print(compile_flags(find_board(sys.argv[1])))
