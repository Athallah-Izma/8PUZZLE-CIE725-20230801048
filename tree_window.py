"""
Jendela visualisasi Search Tree GUI (SearchTreeWindow).

Menampilkan pohon pencarian top-down (node berbentuk oval dengan garis penghubung lurus
dan label aksi, mirip diagram tree klasik BFS/DFS/A*), lengkap dengan:
- Filter tampilan: 'Solution + Branches' vs 'First N Expanded'
- Batas tampilan node (40 / 80 / 150) agar tetap rapi pada puzzle sulit
- Zoom (- / 100% / +) dan geser kanvas (click-and-drag pan + scrollbar)
- Node Inspector di bagian bawah dengan preview papan mini 3x3
"""

import tkinter as tk
from tkinter import ttk
from typing import Callable

import algorithms
import puzzle
import theme

_ACTION_SHORT: dict[str, str] = {
    "Up": "U",
    "Down": "D",
    "Left": "L",
    "Right": "R",
}


def _format_score(val: float) -> str:
    if float(val).is_integer():
        return str(int(val))
    return f"{val:.1f}"


class SearchTreeWindow:
    """Jendela Toplevel GUI non-modal untuk memvisualisasikan Search Tree algoritma AI."""

    def __init__(
        self,
        parent: tk.Tk,
        initial_result: algorithms.SearchResult | None = None,
        on_close: Callable[[], None] | None = None,
    ) -> None:
        self.parent = parent
        self.on_close_callback = on_close
        self.result: algorithms.SearchResult | None = initial_result

        self.var_view = tk.StringVar(value="Solution + Branches")
        self.var_max_nodes = tk.StringVar(value="80")
        self.zoom: float = 1.0

        self._node_by_id: dict[int, algorithms.TreeNodeRecord] = {}
        self._selected_node_id: int | None = None
        self._node_hitboxes: list[tuple[int, float, float, float, float]] = []
        self._drag_moved: bool = False
        self._mini_cells: list[tk.Label] = []

        self.window = tk.Toplevel(parent)
        self.window.title("Search Tree — CIE725")
        self.window.configure(bg=theme.BG_WINDOW)
        self.window.geometry("880x660")
        self.window.minsize(720, 540)
        self.window.protocol("WM_DELETE_WINDOW", self.close)

        self._build_ui()
        self._position_beside_parent()
        self._render()

    def _position_beside_parent(self) -> None:
        self.parent.update_idletasks()
        screen_w = self.window.winfo_screenwidth()
        screen_h = self.window.winfo_screenheight()
        x = max(20, (screen_w - 880) // 2)
        y = max(20, (screen_h - 660) // 2)
        self.window.geometry(f"880x660+{x}+{y}")

    def _build_ui(self) -> None:
        # Toolbar atas
        toolbar_wrap = tk.Frame(
            self.window,
            bg=theme.BG_BAR,
            highlightthickness=1,
            highlightbackground=theme.BORDER_HAIRLINE,
            padx=16,
            pady=10,
        )
        toolbar_wrap.pack(fill="x")

        top_row = tk.Frame(toolbar_wrap, bg=theme.BG_BAR)
        top_row.pack(fill="x")

        tk.Label(
            top_row,
            text="Search Tree",
            font=theme.FONT_TITLE,
            bg=theme.BG_BAR,
            fg=theme.TEXT_PRIMARY,
        ).pack(side="left")

        self.lbl_summary = tk.Label(
            top_row,
            text="No solver run yet",
            font=theme.FONT_META,
            bg=theme.BG_BAR,
            fg=theme.TEXT_MUTED,
        )
        self.lbl_summary.pack(side="right", pady=(4, 0))

        ctrl_row = tk.Frame(toolbar_wrap, bg=theme.BG_BAR)
        ctrl_row.pack(fill="x", pady=(8, 0))

        tk.Label(ctrl_row, text="View", font=theme.FONT_META, bg=theme.BG_BAR, fg=theme.TEXT_SECONDARY).pack(
            side="left", padx=(0, 6)
        )
        self.cmb_view = ttk.Combobox(
            ctrl_row,
            textvariable=self.var_view,
            values=["Solution + Branches", "First N Expanded"],
            state="readonly",
            width=19,
            style="Light.TCombobox",
            font=theme.FONT_META,
        )
        self.cmb_view.pack(side="left", padx=(0, 14))
        self.cmb_view.bind("<<ComboboxSelected>>", self._on_filter_changed)

        tk.Label(ctrl_row, text="Max Nodes", font=theme.FONT_META, bg=theme.BG_BAR, fg=theme.TEXT_SECONDARY).pack(
            side="left", padx=(0, 6)
        )
        self.cmb_max = ttk.Combobox(
            ctrl_row,
            textvariable=self.var_max_nodes,
            values=["40", "80", "150"],
            state="readonly",
            width=5,
            style="Light.TCombobox",
            font=theme.FONT_META,
        )
        self.cmb_max.pack(side="left", padx=(0, 14))
        self.cmb_max.bind("<<ComboboxSelected>>", self._on_filter_changed)

        zoom_box = tk.Frame(ctrl_row, bg=theme.BG_BAR)
        zoom_box.pack(side="right")
        tk.Label(zoom_box, text="Zoom", font=theme.FONT_META, bg=theme.BG_BAR, fg=theme.TEXT_SECONDARY).pack(
            side="left", padx=(0, 6)
        )
        self._make_small_btn(zoom_box, "-", lambda: self._set_zoom(self.zoom - 0.15)).pack(side="left", padx=(0, 3))
        self.btn_zoom_reset = self._make_small_btn(zoom_box, "100%", lambda: self._set_zoom(1.0))
        self.btn_zoom_reset.pack(side="left", padx=(0, 3))
        self._make_small_btn(zoom_box, "+", lambda: self._set_zoom(self.zoom + 0.15)).pack(side="left")

        # Legend strip tenang di bawah toolbar
        legend = tk.Frame(
            self.window,
            bg=theme.BG_WINDOW,
            highlightthickness=1,
            highlightbackground=theme.BORDER_HAIRLINE,
            padx=16,
            pady=6,
        )
        legend.pack(fill="x")

        legend_items = [
            ("Start", theme.BG_NODE_START, theme.TEXT_PRIMARY),
            ("Solution path", theme.BG_NODE_SOLUTION, theme.ACCENT_COBALT),
            ("Goal", theme.BG_NODE_GOAL, theme.SEMANTIC_POSITIVE),
            ("Explored", theme.BG_WINDOW, theme.TEXT_SECONDARY),
            ("Frontier", theme.BG_BAR, theme.BORDER_HOVER),
        ]
        for label_txt, fill_c, border_c in legend_items:
            item = tk.Frame(legend, bg=theme.BG_WINDOW)
            item.pack(side="left", padx=(0, 16))
            swatch = tk.Canvas(item, width=14, height=14, bg=theme.BG_WINDOW, highlightthickness=0, bd=0)
            swatch.create_oval(2, 2, 12, 12, fill=fill_c, outline=border_c, width=1.5)
            swatch.pack(side="left", padx=(0, 5))
            tk.Label(item, text=label_txt, font=theme.FONT_META, bg=theme.BG_WINDOW, fg=theme.TEXT_SECONDARY).pack(
                side="left"
            )

        tk.Label(
            legend,
            text="Click node to inspect · Drag canvas to pan",
            font=theme.FONT_META,
            bg=theme.BG_WINDOW,
            fg=theme.TEXT_MUTED,
        ).pack(side="right")

        # Kanvas utama Search Tree
        canvas_wrap = tk.Frame(self.window, bg=theme.BG_WINDOW)
        canvas_wrap.pack(fill="both", expand=True)

        self.scroll_y = tk.Scrollbar(canvas_wrap, orient="vertical")
        self.scroll_x = tk.Scrollbar(canvas_wrap, orient="horizontal")
        self.canvas = tk.Canvas(
            canvas_wrap,
            bg=theme.BG_WINDOW,
            highlightthickness=0,
            bd=0,
            xscrollcommand=self.scroll_x.set,
            yscrollcommand=self.scroll_y.set,
        )
        self.scroll_y.configure(command=self.canvas.yview)
        self.scroll_x.configure(command=self.canvas.xview)

        self.scroll_y.pack(side="right", fill="y")
        self.scroll_x.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.canvas.bind("<ButtonPress-1>", self._on_canvas_press)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)

        # Panel bawah: Node Inspector + mini 3x3 board
        inspector = tk.Frame(
            self.window,
            bg=theme.BG_BAR,
            highlightthickness=1,
            highlightbackground=theme.BORDER_HAIRLINE,
            padx=16,
            pady=10,
        )
        inspector.pack(fill="x")

        mini_tray = tk.Frame(inspector, bg=theme.BG_TRAY, padx=4, pady=4)
        mini_tray.pack(side="left", padx=(0, 16))
        for idx in range(9):
            r, c = divmod(idx, puzzle.GRID_SIZE)
            cell = tk.Label(
                mini_tray,
                text="",
                width=2,
                font=theme.FONT_MONO,
                bg=theme.BG_WINDOW,
                fg=theme.TEXT_PRIMARY,
                relief="flat",
            )
            cell.grid(row=r, column=c, padx=1, pady=1, ipady=2)
            self._mini_cells.append(cell)

        info_box = tk.Frame(inspector, bg=theme.BG_BAR)
        info_box.pack(side="left", fill="both", expand=True)

        self.lbl_insp_title = tk.Label(
            info_box,
            text="Node Inspector",
            font=theme.FONT_BTN,
            bg=theme.BG_BAR,
            fg=theme.TEXT_PRIMARY,
            anchor="w",
        )
        self.lbl_insp_title.pack(fill="x")

        self.lbl_insp_scores = tk.Label(
            info_box,
            text="Select any node in the tree to inspect its state and heuristic scores",
            font=theme.FONT_MONO_SM,
            bg=theme.BG_BAR,
            fg=theme.TEXT_SECONDARY,
            anchor="w",
        )
        self.lbl_insp_scores.pack(fill="x", pady=(4, 2))

        self.lbl_insp_state = tk.Label(
            info_box,
            text="",
            font=theme.FONT_MONO_SM,
            bg=theme.BG_BAR,
            fg=theme.TEXT_MUTED,
            anchor="w",
        )
        self.lbl_insp_state.pack(fill="x")

    def _make_small_btn(self, parent: tk.Widget, text: str, command) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=theme.FONT_BTN,
            bg=theme.BG_BTN_SECONDARY,
            fg=theme.TEXT_PRIMARY,
            activebackground=theme.BG_BTN_SECONDARY_HOVER,
            activeforeground=theme.TEXT_PRIMARY,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=theme.BORDER_HAIRLINE,
            cursor="hand2",
            padx=8,
            pady=2,
        )

    # --- Kontrol Publik ---

    def set_view_mode(self, mode: str) -> None:
        if mode in ("Solution + Branches", "First N Expanded"):
            self.var_view.set(mode)
            self._render()

    def update_result(self, result: algorithms.SearchResult | None) -> None:
        self.result = result
        self._selected_node_id = None
        self._render()

    def select_node(self, node_id: int) -> None:
        if node_id not in self._node_by_id:
            return
        self._selected_node_id = node_id
        self._render()

    def focus(self) -> None:
        self.window.deiconify()
        self.window.lift()
        self.window.focus_force()

    def close(self) -> None:
        if self.on_close_callback is not None:
            self.on_close_callback()
        self.window.destroy()

    # --- Event Handlers ---

    def _on_filter_changed(self, event=None) -> None:
        if event is not None:
            event.widget.selection_clear()
        self._render()

    def _set_zoom(self, value: float) -> None:
        self.zoom = max(0.55, min(1.6, round(value, 2)))
        self.btn_zoom_reset.configure(text=f"{int(round(self.zoom * 100))}%")
        self._render()

    def _on_canvas_press(self, event: tk.Event) -> None:
        self._drag_moved = False
        self.canvas.scan_mark(event.x, event.y)

    def _on_canvas_drag(self, event: tk.Event) -> None:
        self._drag_moved = True
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    def _on_canvas_release(self, event: tk.Event) -> None:
        if self._drag_moved:
            return
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        for node_id, x1, y1, x2, y2 in reversed(self._node_hitboxes):
            if x1 <= cx <= x2 and y1 <= cy <= y2:
                self._selected_node_id = node_id
                self._render()
                break

    # --- Pemilihan Subset & Tata Letak Pohon ---

    def _select_display_subset(
        self,
        nodes: list[algorithms.TreeNodeRecord],
        max_nodes: int,
    ) -> list[algorithms.TreeNodeRecord]:
        by_id = {n.node_id: n for n in nodes}
        if not by_id:
            return []

        selected_ids: set[int] = set()
        if 0 in by_id:
            selected_ids.add(0)

        view_mode = self.var_view.get()

        if view_mode == "Solution + Branches":
            sol_nodes = [n for n in nodes if n.on_solution_path]
            for n in sol_nodes:
                selected_ids.add(n.node_id)

            # Kumpulkan cabang langsung dari node-node di jalur solusi
            sol_id_set = {n.node_id for n in sol_nodes}
            branches = [
                n for n in nodes
                if n.parent_id in sol_id_set and n.node_id not in selected_ids
            ]
            branches.sort(key=lambda n: (n.depth, n.f, n.node_id))
            for b in branches:
                if len(selected_ids) >= max_nodes:
                    break
                selected_ids.add(b.node_id)

            # Jika belum ada jalur solusi (unsolved/limit), isi dengan urutan ekspansi awal
            if not sol_nodes:
                ordered = sorted(
                    nodes,
                    key=lambda n: (n.order if n.order is not None else 10**9, n.node_id),
                )
                for n in ordered:
                    if len(selected_ids) >= max_nodes:
                        break
                    selected_ids.add(n.node_id)
        else:
            ordered = sorted(
                nodes,
                key=lambda n: (n.order if n.order is not None else 10**9, n.node_id),
            )
            for n in ordered:
                if len(selected_ids) >= max_nodes:
                    break
                selected_ids.add(n.node_id)

        # Pastikan seluruh leluhur hingga root (0) ikut terbawa agar pohon selalu terhubung
        for nid in list(selected_ids):
            curr = by_id.get(nid)
            while curr is not None and curr.parent_id is not None:
                if curr.parent_id in selected_ids or curr.parent_id not in by_id:
                    break
                selected_ids.add(curr.parent_id)
                curr = by_id.get(curr.parent_id)

        result = [by_id[nid] for nid in selected_ids]
        result.sort(key=lambda n: (n.depth, n.node_id))
        return result

    def _compute_positions(
        self,
        subset: list[algorithms.TreeNodeRecord],
    ) -> dict[int, tuple[float, float]]:
        """Menghitung koordinat (cx, cy) tanpa tumpang tindih dengan traversal post-order."""
        by_id = {n.node_id: n for n in subset}
        children_map: dict[int, list[int]] = {n.node_id: [] for n in subset}
        roots: list[int] = []

        for n in subset:
            if n.parent_id is not None and n.parent_id in by_id:
                children_map[n.parent_id].append(n.node_id)
            else:
                roots.append(n.node_id)

        for nid in children_map:
            children_map[nid].sort(
                key=lambda cid: (not by_id[cid].on_solution_path, cid)
            )

        raw_x: dict[int, float] = {}
        raw_depth: dict[int, int] = {}
        leaf_counter = [0.0]

        def assign(nid: int, depth: int) -> float:
            raw_depth[nid] = depth
            kids = children_map.get(nid, [])
            if not kids:
                x = leaf_counter[0]
                leaf_counter[0] += 1.0
                raw_x[nid] = x
                return x
            child_xs = [assign(cid, depth + 1) for cid in kids]
            x = (child_xs[0] + child_xs[-1]) / 2.0
            raw_x[nid] = x
            return x

        for r_id in sorted(roots):
            assign(r_id, 0)

        h_step = 110.0 * self.zoom
        v_step = 96.0 * self.zoom
        margin_x = 76.0
        margin_y = 54.0

        positions: dict[int, tuple[float, float]] = {}
        for nid, x_unit in raw_x.items():
            cx = margin_x + x_unit * h_step
            cy = margin_y + raw_depth[nid] * v_step
            positions[nid] = (cx, cy)
        return positions

    # --- Rendering ---

    def _render(self) -> None:
        self.canvas.delete("all")
        self._node_hitboxes.clear()
        self._node_by_id.clear()

        if self.result is None or not self.result.tree_nodes:
            self.lbl_summary.configure(text="No search tree recorded yet", fg=theme.TEXT_MUTED)
            self.canvas.configure(scrollregion=(0, 0, 600, 400))
            self.canvas.create_text(
                380,
                190,
                text="Press Solve on the main window to visualize the AI Search Tree",
                font=theme.FONT_BODY,
                fill=theme.TEXT_MUTED,
            )
            self._update_inspector(None)
            return

        res = self.result
        all_nodes = res.tree_nodes
        max_nodes = int(self.var_max_nodes.get())
        subset = self._select_display_subset(all_nodes, max_nodes)
        self._node_by_id = {n.node_id: n for n in subset}

        algo_txt = "Dijkstra" if res.algorithm == "Dijkstra" else f"{res.algorithm} ({res.heuristic})"
        self.lbl_summary.configure(
            text=f"{algo_txt} · Showing {len(subset)} / {len(all_nodes)} nodes",
            fg=theme.TEXT_SECONDARY,
        )

        # Default pilihan node ke Goal (atau node pertama)
        if self._selected_node_id is None or self._selected_node_id not in self._node_by_id:
            goal_candidates = [n.node_id for n in subset if n.state == puzzle.GOAL_STATE]
            self._selected_node_id = goal_candidates[0] if goal_candidates else subset[0].node_id

        positions = self._compute_positions(subset)
        rx = 34.0 * self.zoom
        ry = 22.0 * self.zoom

        # Pusatkan pohon secara horizontal jika lebih sempit dari lebar kanvas
        canvas_w = max(self.canvas.winfo_width(), 780)
        xs = [pos[0] for pos in positions.values()]
        ys = [pos[1] for pos in positions.values()]
        min_x, max_x = min(xs), max(xs)
        tree_span = max_x - min_x
        if tree_span + 160 < canvas_w:
            shift_x = (canvas_w / 2.0) - (min_x + tree_span / 2.0)
            positions = {nid: (cx + shift_x, cy) for nid, (cx, cy) in positions.items()}
            xs = [pos[0] for pos in positions.values()]
            max_x = max(xs)

        scroll_w = max(canvas_w, max_x + 90.0)
        scroll_h = max(self.canvas.winfo_height(), max(ys) + 80.0)
        self.canvas.configure(scrollregion=(0, 0, scroll_w, scroll_h))

        # 1. Gambar seluruh garis penghubung (edges) terlebih dahulu
        for node in subset:
            if node.parent_id is None or node.parent_id not in positions:
                continue
            parent_node = self._node_by_id[node.parent_id]
            px, py = positions[node.parent_id]
            cx, cy = positions[node.node_id]

            is_sol_edge = node.on_solution_path and parent_node.on_solution_path
            edge_color = theme.ACCENT_COBALT if is_sol_edge else theme.BORDER_HOVER
            edge_width = 2.2 if is_sol_edge else 1.2

            y_start = py + ry
            y_end = cy - ry
            self.canvas.create_line(px, y_start, cx, y_end, fill=edge_color, width=edge_width)

            if node.action:
                mx = (px + cx) / 2.0
                my = (y_start + y_end) / 2.0
                short_lbl = _ACTION_SHORT.get(node.action, node.action[0])
                self.canvas.create_rectangle(
                    mx - 8,
                    my - 7,
                    mx + 8,
                    my + 7,
                    fill=theme.BG_WINDOW,
                    outline="",
                )
                self.canvas.create_text(
                    mx,
                    my,
                    text=short_lbl,
                    font=("Consolas", max(7, int(8 * self.zoom))),
                    fill=theme.ACCENT_COBALT if is_sol_edge else theme.TEXT_MUTED,
                )

        # 2. Gambar seluruh node berbentuk oval
        font_top = ("Consolas", max(7, int(8 * self.zoom)))
        font_bot = ("Consolas", max(7, int(8 * self.zoom)))

        for node in subset:
            cx, cy = positions[node.node_id]
            x1, y1, x2, y2 = cx - rx, cy - ry, cx + rx, cy + ry
            self._node_hitboxes.append((node.node_id, x1, y1, x2, y2))

            is_goal = node.state == puzzle.GOAL_STATE
            is_root = node.node_id == 0
            is_selected = node.node_id == self._selected_node_id

            dash_pattern = ()
            if is_goal:
                fill_c = theme.BG_NODE_GOAL
                border_c = theme.SEMANTIC_POSITIVE
                border_w = 2.2
            elif is_root:
                fill_c = theme.BG_NODE_START
                border_c = theme.TEXT_PRIMARY
                border_w = 2.0
            elif node.on_solution_path:
                fill_c = theme.BG_NODE_SOLUTION
                border_c = theme.ACCENT_COBALT
                border_w = 2.0
            elif node.order is not None:
                fill_c = theme.BG_WINDOW
                border_c = theme.TEXT_SECONDARY
                border_w = 1.3
            else:
                fill_c = theme.BG_BAR
                border_c = theme.BORDER_HOVER
                border_w = 1.1
                dash_pattern = (3, 2)

            if is_selected:
                self.canvas.create_oval(
                    x1 - 4,
                    y1 - 4,
                    x2 + 4,
                    y2 + 4,
                    fill="",
                    outline=theme.TEXT_PRIMARY,
                    width=1.5,
                )

            self.canvas.create_oval(
                x1,
                y1,
                x2,
                y2,
                fill=fill_c,
                outline=border_c,
                width=border_w,
                dash=dash_pattern,
            )

            top_label = "S0" if is_root else ("G" if is_goal else (f"#{node.order}" if node.order else f"n{node.node_id}"))
            if res.algorithm == "Dijkstra":
                bot_label = f"g={node.g}"
            elif res.algorithm == "GBFS":
                bot_label = f"h={_format_score(node.h)}"
            else:
                bot_label = f"f={_format_score(node.f)}"

            self.canvas.create_text(
                cx,
                cy - (6.5 * self.zoom),
                text=top_label,
                font=font_top,
                fill=theme.TEXT_PRIMARY,
            )
            self.canvas.create_text(
                cx,
                cy + (7.5 * self.zoom),
                text=bot_label,
                font=font_bot,
                fill=theme.TEXT_SECONDARY,
            )

        self._update_inspector(self._node_by_id.get(self._selected_node_id))

    def _update_inspector(self, node: algorithms.TreeNodeRecord | None) -> None:
        if node is None:
            for cell in self._mini_cells:
                cell.configure(text="", bg=theme.BG_TRAY)
            self.lbl_insp_title.configure(text="Node Inspector", fg=theme.TEXT_PRIMARY)
            self.lbl_insp_scores.configure(
                text="Select any node in the tree to inspect its state and scores",
                fg=theme.TEXT_SECONDARY,
            )
            self.lbl_insp_state.configure(text="")
            return

        for idx, val in enumerate(node.state):
            cell = self._mini_cells[idx]
            if val == 0:
                cell.configure(text="", bg=theme.BG_TRAY)
            elif val == idx + 1:
                cell.configure(text=str(val), bg=theme.BG_NODE_GOAL)
            else:
                cell.configure(text=str(val), bg=theme.BG_WINDOW)

        if node.state == puzzle.GOAL_STATE:
            role = "Goal State"
            title_color = theme.SEMANTIC_POSITIVE
        elif node.node_id == 0:
            role = "Start Root"
            title_color = theme.TEXT_PRIMARY
        elif node.on_solution_path:
            role = "Solution Path"
            title_color = theme.ACCENT_COBALT
        elif node.order is not None:
            role = "Explored Branch"
            title_color = theme.TEXT_SECONDARY
        else:
            role = "Frontier (Unexpanded)"
            title_color = theme.TEXT_MUTED

        order_txt = f"#{node.order}" if node.order is not None else "Frontier"
        action_txt = node.action if node.action else "Start"
        self.lbl_insp_title.configure(
            text=f"Node #{node.node_id} · {role} · Order: {order_txt} · Action: {action_txt}",
            fg=title_color,
        )
        self.lbl_insp_scores.configure(
            text=f"depth = {node.depth}    g(n) = {node.g}    h(n) = {_format_score(node.h)}    f(n) = {_format_score(node.f)}",
            fg=theme.TEXT_PRIMARY,
        )
        self.lbl_insp_state.configure(
            text=f"State: {node.state}",
            fg=theme.TEXT_MUTED,
        )
