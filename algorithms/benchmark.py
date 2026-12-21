"""
Modul perbandingan algoritma (Compare) dan pengujian massal (Batch Test) untuk Poin B.
"""

from dataclasses import dataclass
from typing import Callable

import puzzle
from algorithms.astar import solve_astar
from algorithms.dijkstra import solve_dijkstra
from algorithms.gbfs import solve_gbfs
from algorithms.result import SearchResult


@dataclass
class BatchTestSummary:
    """Ringkasan hasil pengujian massal terhadap N puzzle acak solvable."""

    total_cases: int
    solved_cases: int
    algorithm: str
    heuristic: str
    avg_steps: float
    min_steps: int
    max_steps: int
    avg_explored: float
    avg_time_ms: float
    total_time_ms: float


def compare_algorithms(start: tuple[int, ...]) -> list[SearchResult]:
    """
    Menjalankan 5 konfigurasi solver pada state awal yang sama untuk membandingkan
    jumlah langkah, node yang dieksplorasi, dan waktu eksekusi.
    """
    return [
        solve_astar(start, "Manhattan"),
        solve_astar(start, "Euclidean"),
        solve_astar(start, "Misplaced"),
        solve_gbfs(start, "Manhattan"),
        solve_dijkstra(start),
    ]


def run_batch_test(
    num_cases: int = 25,
    algorithm: str = "A*",
    heuristic_name: str = "Manhattan",
    progress_callback: Callable[[int, int], None] | None = None,
) -> BatchTestSummary:
    """
    Menguji solver terhadap num_cases papan acak yang valid dan solvable.
    Digunakan untuk membuktikan kemampuan penyelesaian masalah (Poin B).
    """
    if num_cases <= 0:
        raise ValueError("num_cases harus lebih besar dari 0.")

    solved_results: list[SearchResult] = []
    total_time_ms = 0.0

    for idx in range(num_cases):
        state = puzzle.generate_random_solvable()
        if algorithm == "A*":
            res = solve_astar(state, heuristic_name)
        elif algorithm == "GBFS":
            res = solve_gbfs(state, heuristic_name)
        elif algorithm == "Dijkstra":
            res = solve_dijkstra(state)
        else:
            raise ValueError(f"Algoritma tidak dikenal: {algorithm}")

        total_time_ms += res.elapsed_ms
        if res.solved and res.path and puzzle.is_goal(res.path[-1]):
            solved_results.append(res)

        if progress_callback is not None:
            progress_callback(idx + 1, num_cases)

    solved_count = len(solved_results)
    if solved_count > 0:
        steps_list = [r.steps for r in solved_results]
        avg_steps = sum(steps_list) / solved_count
        min_steps = min(steps_list)
        max_steps = max(steps_list)
        avg_explored = sum(r.explored_nodes for r in solved_results) / solved_count
        avg_time_ms = sum(r.elapsed_ms for r in solved_results) / solved_count
    else:
        avg_steps = 0.0
        min_steps = 0
        max_steps = 0
        avg_explored = 0.0
        avg_time_ms = 0.0

    used_heuristic = "None" if algorithm == "Dijkstra" else heuristic_name
    return BatchTestSummary(
        total_cases=num_cases,
        solved_cases=solved_count,
        algorithm=algorithm,
        heuristic=used_heuristic,
        avg_steps=avg_steps,
        min_steps=min_steps,
        max_steps=max_steps,
        avg_explored=avg_explored,
        avg_time_ms=avg_time_ms,
        total_time_ms=total_time_ms,
    )
