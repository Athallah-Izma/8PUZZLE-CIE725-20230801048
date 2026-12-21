"""
Jendela terpisah untuk melihat log jejak langkah AI (AI Path Log).

Mendukung dua mode tampilan yang bisa diganti langsung:
1. Terminal : tampilan konsol gelap bergaya CLI dengan papan 3x3 ASCII dan rincian skor.
2. GUI      : tampilan kartu langkah visual putih terang lengkap dengan papan mini 3x3.

Juga mendukung filter scope:
- Path        : hanya lintasan solusi dari Start hingga Goal
- Exploration : seluruh node yang dieksplorasi sesuai urutan pencarian (#1, #2, ...)
"""

import tkinter as tk
from typing import Callable

import algorithms
import puzzle
import theme


def _format_board_ascii(state: tuple[int, ...]) -> list[str]:
    """Mengubah tuple state 9 elemen menjadi 3 baris ASCII rapi (0 -> '.')."""
    lines: list[str] = []
    for r in range(puzzle.GRID_SIZE):
        row_vals = [
            "." if state[r * puzzle.GRID_SIZE + c] == 0 else str(state[r * puzzle.GRID_SIZE + c])
            for c in range(puzzle.GRID_SIZE)
        ]
        lines.append("  " + " ".join(row_vals))
    return lines


def _format_score(val: float) -> str:
    """Memformat nilai numerik heuristik/f agar bulat jika integer, atau 2 desimal."""
    if float(val).is_integer():
        return str(int(val))
    return f"{val:.2f}"


class PathLogWindow:
    """Jendela Toplevel non-modal untuk menampilkan AI Path Log dalam mode Terminal atau GUI."""

    def __init__(
        self,
        parent: tk.Tk,
        initial_result: algorithms.SearchResult | None = None,
        on_close: Callable[[], None] | None = None,
    ) -> None:
        self.parent = parent
        self.on_close_callback = on_close
        self.result: algorithms.SearchResult | None = initial_result
        self.mode: str = "Terminal"
        self.scope: str = "Path"
        self.active_step: int | None = None

        self._step_line_ranges: dict[int, tuple[str, str]] = {}
        self._gui_step_cards: dict[int, tuple[tk.Frame, list[tk.Widget]]] = {}
        self._last_plain_text: str = ""
        self._copy_reset_job: str | None = None

        self.window = tk.Toplevel(parent)
        self.window.title("AI Path Log — CIE725")
        self.window.configure(bg=theme.BG_WINDOW)
        self.window.geometry("600x650")
        self.window.minsize(520, 480)
        self.window.protocol("WM_DELETE_WINDOW", self.close)

        self._build_ui()
        self._position_beside_parent()
        self._render()

    def _position_beside_parent(self) -> None:
        self.parent.update_idletasks()
        px = self.parent.winfo_x() + self.parent.winfo_width() + 16
        py = self.parent.winfo_y()
        screen_w = self.window.winfo_screenwidth()
        if px + 600 > screen_w:
            px = max(20, self.parent.winfo_x() - 616)
        self.window.geometry(f"600x650+{px}+{max(20, py)}")

    def _build_ui(self) -> None:
        # Header atas
        header = tk.Frame(
            self.window,
            bg=theme.BG_BAR,
            highlightthickness=1,
            highlightbackground=theme.BORDER_HAIRLINE,
            padx=16,
            pady=12,
        )
        header.pack(fill="x")

        title_row = tk.Frame(header, bg=theme.BG_BAR)
        title_row.pack(fill="x")

        tk.Label(
            title_row,
            text="AI Path Log",
            font=theme.FONT_TITLE,
            bg=theme.BG_BAR,
            fg=theme.TEXT_PRIMARY,
        ).pack(side="left")

        self.lbl_summary = tk.Label(
            title_row,
            text="No solver run yet",
            font=theme.FONT_META,
            bg=theme.BG_BAR,
            fg=theme.TEXT_MUTED,
        )
        self.lbl_summary.pack(side="right", pady=(4, 0))

        # Toolbar switch mode & scope
        toolbar = tk.Frame(header, bg=theme.BG_BAR)
        toolbar.pack(fill="x", pady=(10, 0))

        tk.Label(toolbar, text="View", font=theme.FONT_META, bg=theme.BG_BAR, fg=theme.TEXT_SECONDARY).pack(
            side="left", padx=(0, 6)
        )
        self.btn_mode_term = self._make_chip(toolbar, "Terminal", lambda: self.set_mode("Terminal"))
        self.btn_mode_term.pack(side="left", padx=(0, 4))
        self.btn_mode_gui = self._make_chip(toolbar, "GUI", lambda: self.set_mode("GUI"))
        self.btn_mode_gui.pack(side="left", padx=(0, 16))

        tk.Label(toolbar, text="Scope", font=theme.FONT_META, bg=theme.BG_BAR, fg=theme.TEXT_SECONDARY).pack(
            side="left", padx=(0, 6)
        )
        self.btn_scope_path = self._make_chip(toolbar, "Solution Path", lambda: self.set_scope("Path"))
        self.btn_scope_path.pack(side="left", padx=(0, 4))
        self.btn_scope_exp = self._make_chip(toolbar, "Exploration", lambda: self.set_scope("Exploration"))
        self.btn_scope_exp.pack(side="left")

        self.btn_copy = self._make_chip(toolbar, "Copy", self._copy_log_to_clipboard)
        self.btn_copy.pack(side="right")

        # Container konten utama
        self.body = tk.Frame(self.window, bg=theme.BG_WINDOW)
        self.body.pack(fill="both", expand=True)

        # --- Frame Mode Terminal ---
        self.term_frame = tk.Frame(self.body, bg=theme.BG_TERM, padx=8, pady=8)
        self.term_scroll_y = tk.Scrollbar(self.term_frame, orient="vertical")
        self.term_scroll_x = tk.Scrollbar(self.term_frame, orient="horizontal")
        self.term_text = tk.Text(
            self.term_frame,
            bg=theme.BG_TERM,
            fg=theme.FG_TERM,
            insertbackground=theme.FG_TERM,
            selectbackground=theme.BG_TERM_ACTIVE,
            font=theme.FONT_MONO,
            relief="flat",
            bd=0,
            padx=10,
            pady=8,
            wrap="none",
            yscrollcommand=self.term_scroll_y.set,
            xscrollcommand=self.term_scroll_x.set,
            state="disabled",
        )
        self.term_scroll_y.configure(command=self.term_text.yview)
        self.term_scroll_x.configure(command=self.term_text.xview)

        self.term_scroll_y.pack(side="right", fill="y")
        self.term_scroll_x.pack(side="bottom", fill="x")
        self.term_text.pack(side="left", fill="both", expand=True)

        self.term_text.tag_configure("header", foreground=theme.FG_TERM_BLUE)
        self.term_text.tag_configure("meta", foreground=theme.FG_TERM_MUTED)
        self.term_text.tag_configure("step_title", foreground=theme.FG_TERM_AMBER)
        self.term_text.tag_configure("goal", foreground=theme.FG_TERM_GREEN)
        self.term_text.tag_configure("board", foreground=theme.FG_TERM)
        self.term_text.tag_configure("active_step", background=theme.BG_TERM_ACTIVE)

        # --- Frame Mode GUI ---
        self.gui_frame = tk.Frame(self.body, bg=theme.BG_WINDOW)
        self.gui_scroll_y = tk.Scrollbar(self.gui_frame, orient="vertical")
        self.gui_canvas = tk.Canvas(
            self.gui_frame,
            bg=theme.BG_WINDOW,
            highlightthickness=0,
            bd=0,
            yscrollcommand=self.gui_scroll_y.set,
        )
        self.gui_scroll_y.configure(command=self.gui_canvas.yview)
        self.gui_scroll_y.pack(side="right", fill="y")
        self.gui_canvas.pack(side="left", fill="both", expand=True)

        self.gui_inner = tk.Frame(self.gui_canvas, bg=theme.BG_WINDOW, padx=16, pady=12)
        self._gui_window_id = self.gui_canvas.create_window((0, 0), window=self.gui_inner, anchor="nw")

        self.gui_inner.bind("<Configure>", self._on_gui_inner_configure)
        self.gui_canvas.bind("<Configure>", self._on_gui_canvas_configure)
        self.gui_canvas.bind("<Enter>", lambda _e: self._bind_mousewheel(True))
        self.gui_canvas.bind("<Leave>", lambda _e: self._bind_mousewheel(False))

    def _make_chip(self, parent: tk.Widget, text: str, command) -> tk.Button:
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
            padx=10,
            pady=3,
        )

    def _style_chip(self, btn: tk.Button, active: bool) -> None:
        if active:
            btn.configure(
                bg=theme.BG_BTN_ACTIVE,
                fg=theme.TEXT_ON_PRIMARY,
                activebackground=theme.BG_BTN_ACTIVE,
                activeforeground=theme.TEXT_ON_PRIMARY,
                highlightbackground=theme.BG_BTN_ACTIVE,
            )
        else:
            btn.configure(
                bg=theme.BG_BTN_SECONDARY,
                fg=theme.TEXT_PRIMARY,
                activebackground=theme.BG_BTN_SECONDARY_HOVER,
                activeforeground=theme.TEXT_PRIMARY,
                highlightbackground=theme.BORDER_HAIRLINE,
            )

    def _on_gui_inner_configure(self, _event=None) -> None:
        self.gui_canvas.configure(scrollregion=self.gui_canvas.bbox("all"))

    def _on_gui_canvas_configure(self, event: tk.Event) -> None:
        self.gui_canvas.itemconfigure(self._gui_window_id, width=event.width)

    def _bind_mousewheel(self, bind: bool) -> None:
        if bind:
            self.window.bind_all("<MouseWheel>", self._on_mousewheel)
        else:
            self.window.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event: tk.Event) -> None:
        if self.mode == "GUI":
            self.gui_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    # --- Kontrol Publik ---

    def set_mode(self, mode: str) -> None:
        if mode not in ("Terminal", "GUI"):
            return
        self.mode = mode
        self._render()

    def set_scope(self, scope: str) -> None:
        if scope not in ("Path", "Exploration"):
            return
        self.scope = scope
        self._render()

    def update_result(self, result: algorithms.SearchResult | None) -> None:
        self.result = result
        self.active_step = None
        self._render()

    def highlight_step(self, step_index: int) -> None:
        """Menyorot langkah yang sedang dianimasikan pada jendela utama."""
        self.active_step = step_index
        if self.scope != "Path":
            return

        if self.mode == "Terminal":
            self.term_text.tag_remove("active_step", "1.0", "end")
            span = self._step_line_ranges.get(step_index)
            if span is not None:
                self.term_text.tag_add("active_step", span[0], span[1])
                self.term_text.see(span[0])
        else:
            for idx, (card, widgets) in self._gui_step_cards.items():
                is_active = idx == step_index
                bg = theme.BG_NODE_SOLUTION if is_active else theme.BG_WINDOW
                border = theme.ACCENT_COBALT if is_active else theme.BORDER_HAIRLINE
                card.configure(bg=bg, highlightbackground=border)
                for w in widgets:
                    w.configure(bg=bg)

    def focus(self) -> None:
        self.window.deiconify()
        self.window.lift()
        self.window.focus_force()

    def close(self) -> None:
        self._bind_mousewheel(False)
        if self._copy_reset_job is not None:
            self.window.after_cancel(self._copy_reset_job)
            self._copy_reset_job = None
        if self.on_close_callback is not None:
            self.on_close_callback()
        self.window.destroy()

    # --- Rendering ---

    def _update_toolbar_state(self) -> None:
        self._style_chip(self.btn_mode_term, self.mode == "Terminal")
        self._style_chip(self.btn_mode_gui, self.mode == "GUI")
        self._style_chip(self.btn_scope_path, self.scope == "Path")
        self._style_chip(self.btn_scope_exp, self.scope == "Exploration")

        if self.result is None:
            self.lbl_summary.configure(text="No solver run yet", fg=theme.TEXT_MUTED)
        else:
            algo_txt = (
                "Dijkstra"
                if self.result.algorithm == "Dijkstra"
                else f"{self.result.algorithm} ({self.result.heuristic})"
            )
            if self.result.solved:
                self.lbl_summary.configure(
                    text=f"{algo_txt} · {self.result.steps} steps · {self.result.explored_nodes} nodes · {self.result.elapsed_ms:.1f} ms",
                    fg=theme.TEXT_SECONDARY,
                )
            else:
                self.lbl_summary.configure(
                    text=f"{algo_txt} · {self.result.status_message}",
                    fg=theme.SEMANTIC_NEGATIVE,
                )

    def _render(self) -> None:
        self._update_toolbar_state()

        if self.mode == "Terminal":
            self.gui_frame.pack_forget()
            self.term_frame.pack(fill="both", expand=True)
            self._render_terminal()
        else:
            self.term_frame.pack_forget()
            self.gui_frame.pack(fill="both", expand=True)
            self._render_gui()

        if self.active_step is not None:
            self.highlight_step(self.active_step)

    def _render_terminal(self) -> None:
        self.term_text.configure(state="normal")
        self.term_text.delete("1.0", "end")
        self._step_line_ranges.clear()
        lines_for_copy: list[str] = []

        def emit(text: str, tag: str | None = None) -> str:
            start_idx = self.term_text.index("end-1c")
            if tag:
                self.term_text.insert("end", text + "\n", (tag,))
            else:
                self.term_text.insert("end", text + "\n")
            lines_for_copy.append(text)
            return start_idx

        if self.result is None:
            emit("$ 8puzzle-solver --log", "header")
            emit("Belum ada hasil solver.", "meta")
            emit("Jalankan tombol Solve pada jendela utama untuk merekam jejak AI.", "meta")
            self._last_plain_text = "\n".join(lines_for_copy)
            self.term_text.configure(state="disabled")
            return

        res = self.result
        algo_txt = "Dijkstra" if res.algorithm == "Dijkstra" else f"{res.algorithm} ({res.heuristic})"
        emit(f"$ solve --algo \"{algo_txt}\"", "header")
        emit(
            f"status={res.status_message} | steps={res.steps} | explored={res.explored_nodes} | time={res.elapsed_ms:.2f} ms",
            "meta",
        )
        emit("-" * 64, "meta")

        if not res.solved:
            emit(f"[ABORTED] {res.status_message}", "step_title")
            self._last_plain_text = "\n".join(lines_for_copy)
            self.term_text.configure(state="disabled")
            return

        if self.scope == "Path":
            sol_nodes = res.get_solution_nodes()
            node_by_step = {idx: sol_nodes[idx] for idx in range(len(sol_nodes))}

            for idx, state in enumerate(res.path):
                rec = node_by_step.get(idx)
                action_label = "START" if idx == 0 else f"SLIDE {res.actions[idx - 1].upper()}"
                is_goal_step = idx == len(res.path) - 1

                if rec is not None:
                    score_txt = f"g={rec.g}  h={_format_score(rec.h)}  f={_format_score(rec.f)}"
                else:
                    score_txt = f"g={idx}"

                title_tag = "goal" if is_goal_step else "step_title"
                goal_suffix = "  [GOAL]" if is_goal_step else ""
                start_pos = emit(
                    f"[STEP {idx:02d}] {action_label:<12} | {score_txt} | state={state}{goal_suffix}",
                    title_tag,
                )
                for board_line in _format_board_ascii(state):
                    emit(board_line, "board")
                end_pos = self.term_text.index("end-1c")
                self._step_line_ranges[idx] = (start_pos, end_pos)
                emit("", None)
        else:
            expanded = [n for n in res.tree_nodes if n.order is not None]
            expanded.sort(key=lambda n: n.order or 0)
            if not expanded:
                emit("Tidak ada node ekspansi yang terekam.", "meta")
            else:
                emit(f"Menampilkan urutan ekspansi ({len(expanded)} node terekam):", "meta")
                limit = 500
                for node in expanded[:limit]:
                    act = node.action if node.action else "START"
                    path_mark = " [PATH]" if node.on_solution_path else ""
                    tag = "goal" if node.on_solution_path else "board"
                    emit(
                        f"#{node.order:04d} | d={node.depth:02d} | g={node.g:02d} h={_format_score(node.h):>5} f={_format_score(node.f):>5} | {act:<6} | {node.state}{path_mark}",
                        tag,
                    )
                if len(expanded) > limit:
                    emit(f"... ({len(expanded) - limit} node lainnya tidak ditampilkan)", "meta")

        self._last_plain_text = "\n".join(lines_for_copy)
        self.term_text.configure(state="disabled")

    def _render_gui(self) -> None:
        for child in self.gui_inner.winfo_children():
            child.destroy()
        self._gui_step_cards.clear()

        if self.result is None:
            tk.Label(
                self.gui_inner,
                text="Belum ada hasil solver.\nTekan Solve pada jendela utama untuk melihat riwayat langkah AI.",
                font=theme.FONT_BODY,
                bg=theme.BG_WINDOW,
                fg=theme.TEXT_MUTED,
                justify="center",
                pady=48,
            ).pack(fill="both", expand=True)
            return

        res = self.result
        if not res.solved:
            tk.Label(
                self.gui_inner,
                text=f"Solver tidak menemukan jalur: {res.status_message}",
                font=theme.FONT_BODY,
                bg=theme.BG_WINDOW,
                fg=theme.SEMANTIC_NEGATIVE,
                pady=32,
            ).pack(fill="x")
            return

        if self.scope == "Path":
            sol_nodes = res.get_solution_nodes()
            for idx, state in enumerate(res.path):
                prev_state = res.path[idx - 1] if idx > 0 else None
                action = res.actions[idx - 1] if idx > 0 else None
                rec = sol_nodes[idx] if idx < len(sol_nodes) else None
                self._create_gui_step_card(idx, state, prev_state, action, rec, idx == len(res.path) - 1)
        else:
            expanded = [n for n in res.tree_nodes if n.order is not None]
            expanded.sort(key=lambda n: n.order or 0)
            limit = 250
            if not expanded:
                tk.Label(
                    self.gui_inner,
                    text="Tidak ada node ekspansi yang terekam.",
                    font=theme.FONT_META,
                    bg=theme.BG_WINDOW,
                    fg=theme.TEXT_MUTED,
                ).pack(pady=24)
                return

            tk.Label(
                self.gui_inner,
                text=f"Urutan node yang dieksplorasi (menampilkan {min(len(expanded), limit)} dari {len(expanded)} node)",
                font=theme.FONT_META,
                bg=theme.BG_WINDOW,
                fg=theme.TEXT_SECONDARY,
                anchor="w",
            ).pack(fill="x", pady=(0, 8))

            for node in expanded[:limit]:
                self._create_gui_exploration_row(node)

        self.gui_canvas.yview_moveto(0.0)

    def _create_gui_step_card(
        self,
        step_idx: int,
        state: tuple[int, ...],
        prev_state: tuple[int, ...] | None,
        action: str | None,
        rec: algorithms.TreeNodeRecord | None,
        is_goal_step: bool,
    ) -> None:
        card_bg = theme.BG_NODE_GOAL if is_goal_step else theme.BG_WINDOW
        border = theme.SEMANTIC_POSITIVE if is_goal_step else theme.BORDER_HAIRLINE
        card = tk.Frame(
            self.gui_inner,
            bg=card_bg,
            highlightthickness=1,
            highlightbackground=border,
            padx=12,
            pady=10,
        )
        card.pack(fill="x", pady=(0, 8))

        # Mini papan 3x3 di kiri
        moved_tile: int | None = None
        if prev_state is not None:
            blank_prev_idx = prev_state.index(0)
            moved_tile = state[blank_prev_idx]

        mini_tray = tk.Frame(card, bg=theme.BG_TRAY, padx=3, pady=3)
        mini_tray.pack(side="left", padx=(0, 14))
        for idx, val in enumerate(state):
            r, c = divmod(idx, puzzle.GRID_SIZE)
            if val == 0:
                cell_bg = theme.BG_TRAY
                txt = ""
            elif val == moved_tile:
                cell_bg = theme.BG_TILE_MOVED
                txt = str(val)
            else:
                cell_bg = theme.BG_WINDOW
                txt = str(val)
            lbl_cell = tk.Label(
                mini_tray,
                text=txt,
                width=2,
                font=theme.FONT_MONO_SM,
                bg=cell_bg,
                fg=theme.TEXT_PRIMARY,
                relief="flat",
            )
            lbl_cell.grid(row=r, column=c, padx=1, pady=1, ipady=1)

        # Info langkah di kanan
        info = tk.Frame(card, bg=card_bg)
        info.pack(side="left", fill="both", expand=True)

        if step_idx == 0:
            heading = "Step 0 · Start State"
        elif is_goal_step:
            heading = f"Step {step_idx} · Slide {action} (Goal Reached)"
        else:
            heading = f"Step {step_idx} · Slide {action}"

        lbl_head = tk.Label(
            info,
            text=heading,
            font=theme.FONT_BTN,
            bg=card_bg,
            fg=theme.SEMANTIC_POSITIVE if is_goal_step else theme.TEXT_PRIMARY,
            anchor="w",
        )
        lbl_head.pack(fill="x")

        if rec is not None:
            metrics_str = f"g(n) = {rec.g}    h(n) = {_format_score(rec.h)}    f(n) = {_format_score(rec.f)}"
        else:
            metrics_str = f"g(n) = {step_idx}"

        lbl_metrics = tk.Label(
            info,
            text=metrics_str,
            font=theme.FONT_MONO_SM,
            bg=card_bg,
            fg=theme.TEXT_SECONDARY,
            anchor="w",
        )
        lbl_metrics.pack(fill="x", pady=(4, 2))

        lbl_state = tk.Label(
            info,
            text=f"State: {state}",
            font=theme.FONT_MONO_SM,
            bg=card_bg,
            fg=theme.TEXT_MUTED,
            anchor="w",
        )
        lbl_state.pack(fill="x")

        self._gui_step_cards[step_idx] = (card, [info, lbl_head, lbl_metrics, lbl_state])

    def _create_gui_exploration_row(self, node: algorithms.TreeNodeRecord) -> None:
        row_bg = theme.BG_NODE_SOLUTION if node.on_solution_path else theme.BG_WINDOW
        row = tk.Frame(
            self.gui_inner,
            bg=row_bg,
            highlightthickness=1,
            highlightbackground=theme.BORDER_HAIRLINE,
            padx=10,
            pady=6,
        )
        row.pack(fill="x", pady=(0, 4))

        act = node.action if node.action else "Start"
        tk.Label(
            row,
            text=f"#{node.order:03d}",
            width=5,
            anchor="w",
            font=theme.FONT_MONO_SM,
            bg=row_bg,
            fg=theme.TEXT_PRIMARY,
        ).pack(side="left")

        tk.Label(
            row,
            text=f"{act:<6}",
            width=7,
            anchor="w",
            font=theme.FONT_META,
            bg=row_bg,
            fg=theme.TEXT_SECONDARY,
        ).pack(side="left")

        tk.Label(
            row,
            text=f"g={node.g} h={_format_score(node.h)} f={_format_score(node.f)}",
            width=20,
            anchor="w",
            font=theme.FONT_MONO_SM,
            bg=row_bg,
            fg=theme.TEXT_SECONDARY,
        ).pack(side="left")

        tk.Label(
            row,
            text=str(node.state),
            anchor="w",
            font=theme.FONT_MONO_SM,
            bg=row_bg,
            fg=theme.TEXT_MUTED,
        ).pack(side="left", fill="x", expand=True)

        if node.on_solution_path:
            tk.Label(
                row,
                text="PATH",
                font=theme.FONT_MONO_SM,
                bg=row_bg,
                fg=theme.SEMANTIC_POSITIVE,
            ).pack(side="right")

    def _copy_log_to_clipboard(self) -> None:
        if not self._last_plain_text:
            return
        self.window.clipboard_clear()
        self.window.clipboard_append(self._last_plain_text)
        self.btn_copy.configure(text="Copied")
        if self._copy_reset_job is not None:
            self.window.after_cancel(self._copy_reset_job)
        self._copy_reset_job = self.window.after(1400, lambda: self.btn_copy.configure(text="Copy"))
