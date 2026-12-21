"""
Fungsi heuristik h(n) untuk algoritma Informed Search (A* dan GBFS) pada 8-Puzzle.

Tiga heuristik yang disediakan sesuai materi kelas CIE725:
- Manhattan Distance (paling optimal dan admissible untuk gerak 4-arah)
- Misplaced Tiles / Hamming Distance
- Euclidean Distance
"""

import math
from typing import Callable

import puzzle

# Posisi target (row, col) untuk setiap angka 1..8 pada GOAL_STATE
GOAL_POS: dict[int, tuple[int, int]] = {
    val: divmod(idx, puzzle.GRID_SIZE)
    for idx, val in enumerate(puzzle.GOAL_STATE)
    if val != 0
}


def manhattan_distance(state: tuple[int, ...]) -> int:
    """Menjumlahkan jarak Manhattan |r - gr| + |c - gc| seluruh tile non-nol."""
    total = 0
    for idx, val in enumerate(state):
        if val == 0:
            continue
        r, c = divmod(idx, puzzle.GRID_SIZE)
        gr, gc = GOAL_POS[val]
        total += abs(r - gr) + abs(c - gc)
    return total


def misplaced_tiles(state: tuple[int, ...]) -> int:
    """Menghitung jumlah tile non-nol yang belum berada pada posisi targetnya."""
    count = 0
    for idx, val in enumerate(state):
        if val != 0 and val != puzzle.GOAL_STATE[idx]:
            count += 1
    return count


def euclidean_distance(state: tuple[int, ...]) -> float:
    """Menjumlahkan jarak garis lurus Euclidean seluruh tile non-nol ke targetnya."""
    total = 0.0
    for idx, val in enumerate(state):
        if val == 0:
            continue
        r, c = divmod(idx, puzzle.GRID_SIZE)
        gr, gc = GOAL_POS[val]
        total += math.hypot(r - gr, c - gc)
    return total


HEURISTICS: dict[str, Callable[[tuple[int, ...]], float]] = {
    "Manhattan": manhattan_distance,
    "Misplaced": misplaced_tiles,
    "Euclidean": euclidean_distance,
}


def get_heuristic(name: str) -> Callable[[tuple[int, ...]], float]:
    """Mengambil fungsi heuristik berdasarkan namanya, atau melempar ValueError."""
    if name not in HEURISTICS:
        raise ValueError(f"Heuristik tidak dikenal: {name}")
    return HEURISTICS[name]
