"""
Modul logika domain 8-Puzzle dan pemodelan State Space Graph G = (V, E).

Setiap state papan 3x3 direpresentasikan sebagai tuple berisi 9 bilangan bulat (0..8),
dengan angka 0 sebagai petak kosong (blank). Modul ini murni menggunakan library
standar Python tanpa ketergantungan GUI.
"""

import random
from typing import Iterable

GRID_SIZE = 3
GOAL_STATE: tuple[int, ...] = (1, 2, 3, 4, 5, 6, 7, 8, 0)

TOTAL_STATES = 362880       # 9! total konfigurasi permutasi papan 3x3
SOLVABLE_STATES = 181440    # 9! / 2 konfigurasi dengan inversi genap

PRESETS: dict[str, tuple[int, ...]] = {
    "Easy": (1, 2, 3, 7, 4, 6, 5, 0, 8),
    "Medium": (2, 3, 6, 1, 4, 8, 7, 5, 0),
    "Hard": (7, 2, 4, 5, 0, 6, 8, 3, 1),
    "Max (31)": (8, 6, 7, 2, 5, 4, 3, 0, 1),
}

# Arah perpindahan tile masuk ke slot kosong (Up = tile di bawah kosong naik ke atas)
_DIRECTION_DELTAS: dict[str, tuple[int, int]] = {
    "Up": (1, 0),
    "Down": (-1, 0),
    "Left": (0, 1),
    "Right": (0, -1),
}


def is_valid_state(state: Iterable[int]) -> bool:
    """Memeriksa apakah state terdiri dari tepat 9 angka unik 0 sampai 8."""
    try:
        items = tuple(state)
    except TypeError:
        return False
    return len(items) == 9 and set(items) == set(range(9))


def is_goal(state: tuple[int, ...]) -> bool:
    """Mengembalikan True jika state saat ini sudah sama dengan GOAL_STATE."""
    return state == GOAL_STATE


def count_inversions(state: tuple[int, ...]) -> int:
    """
    Menghitung jumlah inversi pada state (mengabaikan angka 0 / petak kosong).

    Inversi terjadi untuk setiap pasangan indeks (i, j) dengan i < j,
    state[i] != 0, state[j] != 0, dan state[i] > state[j].
    """
    if not is_valid_state(state):
        raise ValueError(f"State tidak valid: {state}")

    tiles = [val for val in state if val != 0]
    inversions = 0
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inversions += 1
    return inversions


def is_solvable(state: tuple[int, ...]) -> bool:
    """
    Menentukan apakah state 8-Puzzle dapat diselesaikan menuju GOAL_STATE.

    Untuk grid berukuran ganjil (3x3), suatu konfigurasi solvable jika dan hanya jika
    jumlah inversinya bernilai genap (parity inversi == 0).
    """
    return count_inversions(state) % 2 == 0


def find_blank(state: tuple[int, ...]) -> tuple[int, int]:
    """Mengembalikan koordinat (row, col) dari petak kosong (0)."""
    idx = state.index(0)
    return divmod(idx, GRID_SIZE)


def get_neighbors(state: tuple[int, ...]) -> list[tuple[str, tuple[int, ...]]]:
    """
    Menghasilkan daftar edge valid (aksi, next_state) dari state saat ini
    pada State Space Graph G = (V, E).
    """
    blank_row, blank_col = find_blank(state)
    blank_idx = blank_row * GRID_SIZE + blank_col
    neighbors: list[tuple[str, tuple[int, ...]]] = []

    for action, (dr, dc) in _DIRECTION_DELTAS.items():
        tile_row = blank_row + dr
        tile_col = blank_col + dc
        if 0 <= tile_row < GRID_SIZE and 0 <= tile_col < GRID_SIZE:
            tile_idx = tile_row * GRID_SIZE + tile_col
            next_list = list(state)
            next_list[blank_idx], next_list[tile_idx] = next_list[tile_idx], next_list[blank_idx]
            neighbors.append((action, tuple(next_list)))

    return neighbors


def can_move_tile(state: tuple[int, ...], tile_index: int) -> bool:
    """Mengembalikan True jika tile pada tile_index bertetangga ortogonal dengan petak kosong."""
    if not (0 <= tile_index < 9) or state[tile_index] == 0:
        return False
    blank_row, blank_col = find_blank(state)
    tile_row, tile_col = divmod(tile_index, GRID_SIZE)
    return abs(blank_row - tile_row) + abs(blank_col - tile_col) == 1


def move_tile(state: tuple[int, ...], tile_index: int) -> tuple[int, ...] | None:
    """
    Menggeser tile pada tile_index ke petak kosong jika valid.
    Mengembalikan tuple state baru, atau None jika langkah tidak valid.
    """
    if not can_move_tile(state, tile_index):
        return None
    blank_idx = state.index(0)
    next_list = list(state)
    next_list[blank_idx], next_list[tile_index] = next_list[tile_index], next_list[blank_idx]
    return tuple(next_list)


def move_by_direction(state: tuple[int, ...], direction: str) -> tuple[int, ...] | None:
    """
    Menggeser tile berdasarkan arah ('Up', 'Down', 'Left', 'Right').
    Mengembalikan tuple state baru, atau None jika mentok batas papan.
    """
    if direction not in _DIRECTION_DELTAS:
        return None
    dr, dc = _DIRECTION_DELTAS[direction]
    blank_row, blank_col = find_blank(state)
    tile_row = blank_row + dr
    tile_col = blank_col + dc
    if not (0 <= tile_row < GRID_SIZE and 0 <= tile_col < GRID_SIZE):
        return None
    return move_tile(state, tile_row * GRID_SIZE + tile_col)


def generate_random_solvable(min_inversions: int = 2) -> tuple[int, ...]:
    """
    Menghasilkan state acak yang dijamin solvable (dari 181.440 state valid)
    dan bukan GOAL_STATE.
    """
    base = list(range(9))
    for _ in range(500):
        random.shuffle(base)
        candidate = tuple(base)
        if candidate != GOAL_STATE and is_solvable(candidate):
            if count_inversions(candidate) >= min_inversions:
                return candidate

    while True:
        random.shuffle(base)
        candidate = tuple(base)
        if candidate != GOAL_STATE and is_solvable(candidate):
            return candidate


def parse_state_string(text: str) -> tuple[int, ...]:
    """
    Mengubah input string seperti '1 2 3 4 5 6 7 8 0', '1,2,3,4,5,6,7,8,0',
    atau '123456780' menjadi tuple state tervalidasi.
    """
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Input papan tidak boleh kosong.")

    if len(cleaned) == 9 and cleaned.isdigit():
        parsed = tuple(int(ch) for ch in cleaned)
    else:
        tokens = cleaned.replace(",", " ").split()
        if len(tokens) != 9:
            raise ValueError("Masukkan tepat 9 angka dari 0 sampai 8.")
        try:
            parsed = tuple(int(tok) for tok in tokens)
        except ValueError as exc:
            raise ValueError("Semua elemen harus berupa angka bulat 0 sampai 8.") from exc

    if not is_valid_state(parsed):
        raise ValueError("Setiap angka 0 sampai 8 harus muncul tepat satu kali.")

    return parsed
