"""
Paket algoritma pencarian AI untuk penyelesaian 8-Puzzle.

Menyediakan akses terpusat ke A*, Greedy Best-First Search (GBFS), Dijkstra,
fungsi heuristik, perbandingan algoritma, dan pengujian massal.
"""

from algorithms.astar import solve_astar
from algorithms.benchmark import BatchTestSummary, compare_algorithms, run_batch_test
from algorithms.dijkstra import solve_dijkstra
from algorithms.gbfs import solve_gbfs
from algorithms.heuristics import HEURISTICS
from algorithms.result import SearchResult, TreeNodeRecord

ALGORITHMS: tuple[str, ...] = ("A*", "GBFS", "Dijkstra")


def run_solver(
    start: tuple[int, ...],
    algorithm: str = "A*",
    heuristic_name: str = "Manhattan",
    record_tree: bool = False,
) -> SearchResult:
    """Dispatcher terpadu untuk menjalankan solver pilihan pengguna."""
    if algorithm == "A*":
        return solve_astar(start, heuristic_name, record_tree=record_tree)
    if algorithm == "GBFS":
        return solve_gbfs(start, heuristic_name, record_tree=record_tree)
    if algorithm == "Dijkstra":
        return solve_dijkstra(start, record_tree=record_tree)
    raise ValueError(f"Algoritma tidak dikenal: {algorithm}")


__all__ = [
    "ALGORITHMS",
    "BatchTestSummary",
    "HEURISTICS",
    "SearchResult",
    "TreeNodeRecord",
    "compare_algorithms",
    "run_batch_test",
    "run_solver",
    "solve_astar",
    "solve_dijkstra",
    "solve_gbfs",
]
