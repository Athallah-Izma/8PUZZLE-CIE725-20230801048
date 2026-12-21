"""
Struktur hasil pencarian (SearchResult), rekaman node Search Tree (TreeNodeRecord),
dan utilitas rekonstruksi jalur.
"""

from dataclasses import dataclass, field
from typing import Callable


@dataclass
class TreeNodeRecord:
    """Menyimpan informasi satu node di dalam Search Tree selama eksekusi solver."""

    node_id: int
    parent_id: int | None
    state: tuple[int, ...]
    action: str | None
    depth: int
    g: int
    h: float
    f: float
    order: int | None = None
    on_solution_path: bool = False


@dataclass
class SearchResult:
    """Menyimpan hasil lengkap, metrik performa, dan rekaman Search Tree dari solver."""

    algorithm: str
    heuristic: str
    solved: bool
    path: list[tuple[int, ...]]
    actions: list[str]
    steps: int
    explored_nodes: int
    elapsed_ms: float
    status_message: str
    tree_nodes: list[TreeNodeRecord] = field(default_factory=list)

    def get_solution_nodes(self) -> list[TreeNodeRecord]:
        """
        Mengembalikan daftar TreeNodeRecord yang berkorespondensi dengan lintasan solusi
        berurutan dari start hingga goal.
        """
        if not self.tree_nodes or not self.path:
            return []

        by_state: dict[tuple[int, ...], TreeNodeRecord] = {}
        for node in self.tree_nodes:
            existing = by_state.get(node.state)
            if existing is None or (node.on_solution_path and not existing.on_solution_path):
                by_state[node.state] = node

        ordered: list[TreeNodeRecord] = []
        for state in self.path:
            rec = by_state.get(state)
            if rec is not None:
                ordered.append(rec)
        return ordered


def reconstruct_path(
    parent: dict[tuple[int, ...], tuple[tuple[int, ...] | None, str | None]],
    goal: tuple[int, ...],
) -> tuple[list[tuple[int, ...]], list[str]]:
    """
    Membangun ulang lintasan state dan aksi dari goal mundur ke start.

    Mengembalikan tuple (states, actions) berurutan dari start hingga goal.
    """
    states: list[tuple[int, ...]] = []
    actions: list[str] = []

    current: tuple[int, ...] | None = goal
    while current is not None:
        states.append(current)
        prev_state, action = parent[current]
        if action is not None:
            actions.append(action)
        current = prev_state

    states.reverse()
    actions.reverse()
    return states, actions


def finalize_tree_solution_flags(
    tree_nodes: list[TreeNodeRecord],
    state_to_id: dict[tuple[int, ...], int],
    path: list[tuple[int, ...]],
    actions: list[str],
    h_fn: Callable[[tuple[int, ...]], float] | None = None,
    mode: str = "astar",
) -> None:
    """
    Menandai node-node pada jalur solusi dengan on_solution_path=True.

    Jika ada state di jalur solusi yang tidak sempat terekam karena batas tree_node_limit,
    node tersebut tetap ditambahkan dan ditautkan ke parent-nya agar jalur solusi utuh.
    """
    if not path:
        return

    for idx, state in enumerate(path):
        node_id = state_to_id.get(state)
        if node_id is not None:
            tree_nodes[node_id].on_solution_path = True
            continue

        parent_id = state_to_id.get(path[idx - 1]) if idx > 0 else None
        action = actions[idx - 1] if idx > 0 and idx - 1 < len(actions) else None
        g_val = idx
        h_val = float(h_fn(state)) if h_fn is not None else 0.0
        if mode == "gbfs":
            f_val = h_val
        elif mode == "dijkstra":
            f_val = float(g_val)
        else:
            f_val = g_val + h_val

        new_id = len(tree_nodes)
        rec = TreeNodeRecord(
            node_id=new_id,
            parent_id=parent_id,
            state=state,
            action=action,
            depth=idx,
            g=g_val,
            h=h_val,
            f=f_val,
            order=None,
            on_solution_path=True,
        )
        tree_nodes.append(rec)
        state_to_id[state] = new_id
