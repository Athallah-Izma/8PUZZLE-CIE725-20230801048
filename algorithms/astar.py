"""
Implementasi algoritma A* (A-Star) untuk penyelesaian 8-Puzzle.

Fungsi evaluasi: f(n) = g(n) + h(n)
- g(n): jumlah langkah aktual dari start ke state n
- h(n): estimasi biaya heuristik dari state n ke goal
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


def solve_astar(
    start: tuple[int, ...],
    heuristic_name: str = "Manhattan",
    max_nodes: int = 200_000,
    record_tree: bool = False,
    tree_node_limit: int = 30_000,
) -> SearchResult:
    """Menjalankan pencarian jalur optimal A* dari start menuju GOAL_STATE."""
    h_fn = get_heuristic(heuristic_name)
    t0 = time.perf_counter()

    if not puzzle.is_solvable(start):
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchResult(
            algorithm="A*",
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
                order=None,
                on_solution_path=False,
            )
        )
        state_to_id[start] = 0

    if puzzle.is_goal(start):
        if record_tree:
            tree_nodes[0].order = 1
            tree_nodes[0].on_solution_path = True
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchResult(
            algorithm="A*",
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
    # Prioritas (f, h, counter, state) agar node ber-h lebih kecil diprioritaskan saat f sama
    open_heap: list[tuple[float, float, int, tuple[int, ...]]] = [
        (start_h, start_h, counter, start)
    ]
    g_score: dict[tuple[int, ...], int] = {start: 0}
    parent: dict[tuple[int, ...], tuple[tuple[int, ...] | None, str | None]] = {
        start: (None, None)
    }
    closed: set[tuple[int, ...]] = set()
    explored = 0

    while open_heap:
        _f, _h, _cnt, current = heapq.heappop(open_heap)
        if current in closed:
            continue

        closed.add(current)
        explored += 1

        if record_tree and current in state_to_id:
            tree_nodes[state_to_id[current]].order = explored

        if current == puzzle.GOAL_STATE:
            states, actions = reconstruct_path(parent, current)
            if record_tree:
                finalize_tree_solution_flags(
                    tree_nodes, state_to_id, states, actions, h_fn=h_fn, mode="astar"
                )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return SearchResult(
                algorithm="A*",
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
                algorithm="A*",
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

        tentative_g = g_score[current] + 1
        current_id = state_to_id.get(current) if record_tree else None

        for action, neighbor in puzzle.get_neighbors(current):
            if neighbor in closed:
                continue
            if tentative_g < g_score.get(neighbor, float("inf")):
                g_score[neighbor] = tentative_g
                parent[neighbor] = (current, action)
                h_val = float(h_fn(neighbor))
                f_val = tentative_g + h_val
                counter += 1
                heapq.heappush(open_heap, (f_val, h_val, counter, neighbor))

                if record_tree and current_id is not None:
                    existing_id = state_to_id.get(neighbor)
                    if existing_id is not None:
                        rec = tree_nodes[existing_id]
                        rec.parent_id = current_id
                        rec.action = action
                        rec.depth = tentative_g
                        rec.g = tentative_g
                        rec.f = f_val
                    elif len(tree_nodes) < tree_node_limit:
                        new_id = len(tree_nodes)
                        tree_nodes.append(
                            TreeNodeRecord(
                                node_id=new_id,
                                parent_id=current_id,
                                state=neighbor,
                                action=action,
                                depth=tentative_g,
                                g=tentative_g,
                                h=h_val,
                                f=f_val,
                            )
                        )
                        state_to_id[neighbor] = new_id

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return SearchResult(
        algorithm="A*",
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
