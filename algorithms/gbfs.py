"""
Implementasi algoritma Greedy Best-First Search (GBFS) untuk 8-Puzzle.

Fungsi evaluasi: f(n) = h(n)
Algoritma ini mengekspansi node dengan nilai heuristik terkecil tanpa memperhitungkan
biaya langkah yang sudah ditempuh g(n), sehingga cepat tetapi tidak selalu optimal.
"""

import heapq
import time

import puzzle
from algorithms.heuristics import get_heuristic
from algorithms.result import (
    SearchResult,
    TreeNodeRecord,
    finalize_tree_solution_flags,
    reconstruct_path,
)


def solve_gbfs(
    start: tuple[int, ...],
    heuristic_name: str = "Manhattan",
    max_nodes: int = 200_000,
    record_tree: bool = False,
    tree_node_limit: int = 30_000,
) -> SearchResult:
    """Menjalankan Greedy Best-First Search dari start menuju GOAL_STATE."""
    h_fn = get_heuristic(heuristic_name)
    t0 = time.perf_counter()

    if not puzzle.is_solvable(start):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchResult(
            algorithm="GBFS",
            heuristic=heuristic_name,
            solved=False,
            path=[],
            actions=[],
            steps=0,
            explored_nodes=0,
            elapsed_ms=elapsed_ms,
            status_message="Unsolvable (odd inversions)",
        )

    start_h = float(h_fn(start))
    tree_nodes: list[TreeNodeRecord] = []
    state_to_id: dict[tuple[int, ...], int] = {}
    if record_tree:
        tree_nodes.append(
            TreeNodeRecord(
                node_id=0,
                parent_id=None,
                state=start,
                action=None,
                depth=0,
                g=0,
                h=start_h,
                f=start_h,
            )
        )
        state_to_id[start] = 0

    if puzzle.is_goal(start):
        if record_tree:
            tree_nodes[0].order = 1
            tree_nodes[0].on_solution_path = True
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchResult(
            algorithm="GBFS",
            heuristic=heuristic_name,
            solved=True,
            path=[start],
            actions=[],
            steps=0,
            explored_nodes=0,
            elapsed_ms=elapsed_ms,
            status_message="Already solved",
            tree_nodes=tree_nodes,
        )

    counter = 0
    open_heap: list[tuple[float, int, tuple[int, ...]]] = [
        (start_h, counter, start)
    ]
    g_score: dict[tuple[int, ...], int] = {start: 0}
    visited: set[tuple[int, ...]] = set()
    seen_in_open: set[tuple[int, ...]] = {start}
    parent: dict[tuple[int, ...], tuple[tuple[int, ...] | None, str | None]] = {
        start: (None, None)
    }
    explored = 0

    while open_heap:
        _h, _cnt, current = heapq.heappop(open_heap)
        if current in visited:
            continue

        visited.add(current)
        explored += 1

        if record_tree and current in state_to_id:
            tree_nodes[state_to_id[current]].order = explored

        if current == puzzle.GOAL_STATE:
            states, actions = reconstruct_path(parent, current)
            if record_tree:
                finalize_tree_solution_flags(
                    tree_nodes, state_to_id, states, actions, h_fn=h_fn, mode="gbfs"
                )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return SearchResult(
                algorithm="GBFS",
                heuristic=heuristic_name,
                solved=True,
                path=states,
                actions=actions,
                steps=len(actions),
                explored_nodes=explored,
                elapsed_ms=elapsed_ms,
                status_message="Solved",
                tree_nodes=tree_nodes,
            )

        if explored >= max_nodes:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return SearchResult(
                algorithm="GBFS",
                heuristic=heuristic_name,
                solved=False,
                path=[],
                actions=[],
                steps=0,
                explored_nodes=explored,
                elapsed_ms=elapsed_ms,
                status_message="Node limit reached",
                tree_nodes=tree_nodes,
            )

        next_depth = g_score[current] + 1
        current_id = state_to_id.get(current) if record_tree else None

        for action, neighbor in puzzle.get_neighbors(current):
            if neighbor in visited or neighbor in seen_in_open:
                continue
            seen_in_open.add(neighbor)
            g_score[neighbor] = next_depth
            parent[neighbor] = (current, action)
            h_val = float(h_fn(neighbor))
            counter += 1
            heapq.heappush(open_heap, (h_val, counter, neighbor))

            if record_tree and current_id is not None and len(tree_nodes) < tree_node_limit:
                new_id = len(tree_nodes)
                tree_nodes.append(
                    TreeNodeRecord(
                        node_id=new_id,
                        parent_id=current_id,
                        state=neighbor,
                        action=action,
                        depth=next_depth,
                        g=next_depth,
                        h=h_val,
                        f=h_val,
                    )
                )
                state_to_id[neighbor] = new_id

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return SearchResult(
        algorithm="GBFS",
        heuristic=heuristic_name,
        solved=False,
        path=[],
        actions=[],
        steps=0,
        explored_nodes=explored,
        elapsed_ms=elapsed_ms,
        status_message="No path found",
        tree_nodes=tree_nodes,
    )
