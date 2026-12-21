"""
Antarmuka grafis (GUI) Tkinter untuk permainan 8-Puzzle dan AI Solver (Tahap 2).

Tata letak mengikuti wireframe:
- Papan 3x3 di bagian tengah atas di atas latar putih terang (#FFFFFF).
- 4 bilah kontrol sejajar penuh selebar panel (520 px) di bagian bawah tanpa terpotong:
  1. Bar Status & Metrik (Moves, Time, Solvability / Inversion count)
  2. Bar Kontrol Utama (Shuffle, Reset, Custom)
  3. Bar Preset Kesulitan (Easy, Medium, Hard, Max (31))
  4. Bar AI Solver (Algorithm, Heuristic, Solve/Stop, Hint, Speed, Compare, Batch Test, Telemetry)
"""

from enum import Enum
import threading
import tkinter as tk
from tkinter import ttk

import algorithms
from log_window import PathLogWindow
import puzzle
import theme
from tree_window import SearchTreeWindow

_SPEED_DELAYS_MS: dict[str, int] = {
    "Slow": 420,
    "Normal": 200,
    "Fast": 70,
}

_BTN_STYLES: dict[str, tuple[str, str, str, str]] = {
    "secondary": (
        theme.BG_BTN_SECONDARY,
        theme.TEXT_PRIMARY,
        theme.BG_BTN_SECONDARY_HOVER,
        theme.BORDER_HAIRLINE,
    ),
    "primary": (
        theme.BG_BTN_PRIMARY,
        theme.TEXT_ON_PRIMARY,
        theme.BG_BTN_PRIMARY_HOVER,
        theme.BG_BTN_PRIMARY,
    ),
    "accent": (
        theme.ACCENT_COBALT,
        theme.TEXT_ON_PRIMARY,
        theme.ACCENT_COBALT_HOVER,
        theme.ACCENT_COBALT,
    ),
    "danger": (
        theme.SEMANTIC_NEGATIVE,
        theme.TEXT_ON_PRIMARY,
        theme.SEMANTIC_NEGATIVE_HOVER,
        theme.SEMANTIC_NEGATIVE,
    ),
}


class GameState(Enum):
    """Finite State Machine (FSM) untuk siklus status permainan dan solver 8-Puzzle."""

    IDLE = "IDLE"
    PLAYING = "PLAYING"
    SOLVING = "SOLVING"
    ANIMATING = "ANIMATING"
    SOLVED = "SOLVED"


def draw_rounded_rect(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    radius: float,
    **kwargs,
) -> int:
    """Menggambar persegi panjang bersudut membulat halus pada Canvas Tkinter."""
    r = max(0.0, min(radius, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=24, **kwargs)


def _apply_button_variant(btn: tk.Button, variant: str) -> None:
    """Menerapkan warna normal, hover, dan border tombol sesuai varian."""
    bg, fg, hover_bg, border_color = _BTN_STYLES[variant]
    btn._normal_bg = bg      # type: ignore[attr-defined]
    btn._hover_bg = hover_bg # type: ignore[attr-defined]
    btn.configure(
        bg=bg,
        fg=fg,
        activebackground=hover_bg,
        activeforeground=fg,
        highlightbackground=border_color,
        highlightcolor=border_color,
    )


def _create_flat_button(
    parent: tk.Widget,
    text: str,
    command,
    variant: str = "secondary",
    pady: int = 5,
) -> tk.Button:
    """Membuat tombol datar dengan gaya dan efek hover sesuai token tema."""
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        font=theme.FONT_BTN,
        relief="flat",
        bd=0,
        highlightthickness=1,
        cursor="hand2",
        padx=10,
        pady=pady,
    )
    btn._is_active_chip = False  # type: ignore[attr-defined]
    _apply_button_variant(btn, variant)

    def on_enter(_event):
        if getattr(btn, "_is_active_chip", False) or str(btn["state"]) == "disabled":
            return
        btn.configure(bg=btn._hover_bg)  # type: ignore[attr-defined]

    def on_leave(_event):
        if getattr(btn, "_is_active_chip", False):
            return
        btn.configure(bg=btn._normal_bg)  # type: ignore[attr-defined]

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn


def _configure_ttk_styles() -> None:
    """Mengatur tampilan ttk.Combobox agar selaras dengan tema putih terang."""
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Light.TCombobox",
        fieldbackground=theme.BG_WINDOW,
        background=theme.BG_BAR,
        foreground=theme.TEXT_PRIMARY,
        bordercolor=theme.BORDER_HAIRLINE,
        lightcolor=theme.BORDER_HAIRLINE,
        darkcolor=theme.BORDER_HAIRLINE,
        arrowcolor=theme.TEXT_SECONDARY,
        padding=(6, 3),
    )
    style.map(
        "Light.TCombobox",
        fieldbackground=[("readonly", theme.BG_WINDOW), ("disabled", theme.BG_TRAY)],
        foreground=[("readonly", theme.TEXT_PRIMARY), ("disabled", theme.TEXT_MUTED)],
        bordercolor=[("focus", theme.TEXT_PRIMARY)],
    )


class EightPuzzleApp:
    """Kelas utama pengelola tampilan, interaksi, timer, FSM, dan AI Solver 8-Puzzle."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("8-Puzzle — CIE725")
        self.root.configure(bg=theme.BG_WINDOW)
        self.root.resizable(False, False)
        _configure_ttk_styles()

        # State permainan dan FSM
        self.active_preset: str | None = "Easy"
        self.initial_state: tuple[int, ...] = puzzle.PRESETS["Easy"]
        self.current_state: tuple[int, ...] = self.initial_state
        self.fsm_state: GameState = GameState.IDLE

        self.moves: int = 0
        self.elapsed_seconds: int = 0
        self._timer_job: str | None = None
        self._anim_job: str | None = None
        self._hovered_tile_idx: int | None = None
        self._modal_open: bool = False

        # State solver & animasi
        self._solve_token: int = 0
        self._solution_path: list[tuple[int, ...]] = []
        self._solution_index: int = 0
        self._last_result: algorithms.SearchResult | None = None
        self._last_completed_result: algorithms.SearchResult | None = None

        self._log_window: PathLogWindow | None = None
        self._tree_window: SearchTreeWindow | None = None

        self.var_algorithm = tk.StringVar(value="A*")
        self.var_heuristic = tk.StringVar(value="Manhattan")
        self.var_speed = tk.StringVar(value="Normal")

        self.preset_buttons: dict[str, tk.Button] = {}
        self.tile_regions: list[tuple[int, float, float, float, float]] = []

        self._build_layout()
        self._bind_events()
        self._refresh_all()
        self._center_window()

    def _build_layout(self) -> None:
        """Menyusun layout utama: header, papan 3x3 di tengah, 4 bar di bawah, dan footer."""
        container = tk.Frame(
            self.root,
            bg=theme.BG_WINDOW,
            padx=theme.PAD_WINDOW_X,
            pady=theme.PAD_WINDOW_Y,
        )
        container.pack()
        container.grid_columnconfigure(0, minsize=theme.PANEL_WIDTH)

        # Baris 0: Header sejajar lebar panel
        header = tk.Frame(container, bg=theme.BG_WINDOW)
        header.grid(row=0, column=0, sticky="ew", pady=(0, theme.GAP_HEADER_TO_BOARD))

        tk.Label(
            header,
            text="8-Puzzle",
            font=theme.FONT_TITLE,
            bg=theme.BG_WINDOW,
            fg=theme.TEXT_PRIMARY,
        ).pack(side="left")

        tk.Label(
            header,
            text="CIE725 · 20230801048",
            font=theme.FONT_META,
            bg=theme.BG_WINDOW,
            fg=theme.TEXT_MUTED,
        ).pack(side="right", pady=(4, 0))

        # Baris 1: Papan 3x3 di tengah dengan tombol Log & Tree di sisi kiri bawah
        board_row = tk.Frame(container, bg=theme.BG_WINDOW)
        board_row.grid(row=1, column=0, sticky="ew", pady=(0, theme.GAP_BOARD_TO_BARS))
        board_row.grid_columnconfigure(0, minsize=theme.SIDE_GUTTER)
        board_row.grid_columnconfigure(1, weight=1)
        board_row.grid_columnconfigure(2, minsize=theme.SIDE_GUTTER)

        side_actions = tk.Frame(board_row, bg=theme.BG_WINDOW)
        side_actions.grid(row=0, column=0, sticky="sw", padx=(0, 12), pady=(0, 12))
        side_actions.grid_columnconfigure(0, minsize=68)

        self.btn_log = _create_flat_button(side_actions, "Log", self.open_log_window, pady=6)
        self.btn_log.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        self.btn_tree = _create_flat_button(side_actions, "Tree", self.open_tree_window, pady=6)
        self.btn_tree.grid(row=1, column=0, sticky="ew")

        self.canvas = tk.Canvas(
            board_row,
            width=theme.BOARD_SIZE,
            height=theme.BOARD_SIZE,
            bg=theme.BG_WINDOW,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.grid(row=0, column=1)

        # Spacer kanan simetris agar papan tetap tepat di tengah
        tk.Frame(board_row, bg=theme.BG_WINDOW, width=theme.SIDE_GUTTER, height=1).grid(
            row=0, column=2, sticky="s"
        )

        # Baris 2..5: 4 Bilah kontrol selebar PANEL_WIDTH (auto-size tinggi, tanpa clipping)
        self.bar_status = self._make_bar_frame(container, row=2)
        self._build_bar_status()

        self.bar_controls = self._make_bar_frame(container, row=3)
        self._build_bar_controls()

        self.bar_presets = self._make_bar_frame(container, row=4)
        self._build_bar_presets()

        self.bar_solver = self._make_bar_frame(container, row=5, bottom_gap=0)
        self._build_bar_solver()

        # Baris 6: Footer petunjuk kontrol
        tk.Label(
            container,
            text="Click a tile or use Arrow keys / WASD",
            font=theme.FONT_META,
            bg=theme.BG_WINDOW,
            fg=theme.TEXT_MUTED,
        ).grid(row=6, column=0, pady=(theme.GAP_BARS_TO_FOOTER, 0))

    def _make_bar_frame(
        self,
        parent: tk.Widget,
        row: int,
        bottom_gap: int = theme.GAP_BETWEEN_BARS,
    ) -> tk.Frame:
        """Membuat bilah kontrol selebar panel dengan padding nyaman dan tinggi fleksibel."""
        bar = tk.Frame(
            parent,
            bg=theme.BG_BAR,
            highlightthickness=1,
            highlightbackground=theme.BORDER_HAIRLINE,
            padx=14,
            pady=10,
        )
        bar.grid(row=row, column=0, sticky="ew", pady=(0, bottom_gap))
        return bar

    def _build_bar_status(self) -> None:
        """Bar 1: Grid 3 kolom (Moves kiri, Time tengah, Solvability kanan)."""
        self.bar_status.grid_columnconfigure(0, weight=1, uniform="stat")
        self.bar_status.grid_columnconfigure(1, weight=1, uniform="stat")
        self.bar_status.grid_columnconfigure(2, weight=1, uniform="stat")

        moves_box = tk.Frame(self.bar_status, bg=theme.BG_BAR)
        moves_box.grid(row=0, column=0, sticky="w")
        tk.Label(moves_box, text="Moves ", font=theme.FONT_META, bg=theme.BG_BAR, fg=theme.TEXT_MUTED).pack(side="left")
        self.lbl_moves = tk.Label(moves_box, text="0", font=theme.FONT_MONO, bg=theme.BG_BAR, fg=theme.TEXT_PRIMARY)
        self.lbl_moves.pack(side="left")

        time_box = tk.Frame(self.bar_status, bg=theme.BG_BAR)
        time_box.grid(row=0, column=1)
        tk.Label(time_box, text="Time ", font=theme.FONT_META, bg=theme.BG_BAR, fg=theme.TEXT_MUTED).pack(side="left")
        self.lbl_time = tk.Label(time_box, text="00:00", font=theme.FONT_MONO, bg=theme.BG_BAR, fg=theme.TEXT_PRIMARY)
        self.lbl_time.pack(side="left")

        self.lbl_solvability = tk.Label(
            self.bar_status,
            text="Solvable · Inv 4",
            font=theme.FONT_META,
            bg=theme.BG_BAR,
            fg=theme.SEMANTIC_POSITIVE,
            anchor="e",
        )
        self.lbl_solvability.grid(row=0, column=2, sticky="e")

    def _build_bar_controls(self) -> None:
        """Bar 2: Tombol kontrol utama (Shuffle, Reset, Custom)."""
        for col in range(3):
            self.bar_controls.grid_columnconfigure(col, weight=1, uniform="ctrl")

        self.btn_shuffle = _create_flat_button(self.bar_controls, "Shuffle", self.shuffle_board, variant="primary")
        self.btn_shuffle.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.btn_reset = _create_flat_button(self.bar_controls, "Reset", self.reset_board)
        self.btn_reset.grid(row=0, column=1, sticky="ew", padx=3)

        self.btn_custom = _create_flat_button(self.bar_controls, "Custom", self.open_custom_dialog)
        self.btn_custom.grid(row=0, column=2, sticky="ew", padx=(6, 0))

    def _build_bar_presets(self) -> None:
        """Bar 3: Pilihan preset tingkat kesulitan papan."""
        self.bar_presets.grid_columnconfigure(1, weight=1)

        tk.Label(
            self.bar_presets,
            text="Preset",
            font=theme.FONT_META,
            bg=theme.BG_BAR,
            fg=theme.TEXT_SECONDARY,
        ).grid(row=0, column=0, sticky="w", padx=(0, 12))

        chips_holder = tk.Frame(self.bar_presets, bg=theme.BG_BAR)
        chips_holder.grid(row=0, column=1, sticky="ew")

        preset_names = list(puzzle.PRESETS.keys())
        for col in range(len(preset_names)):
            chips_holder.grid_columnconfigure(col, weight=1, uniform="preset")

        for idx, name in enumerate(preset_names):
            btn = _create_flat_button(
                chips_holder,
                name,
                lambda preset_name=name: self.apply_preset(preset_name),
            )
            pad_left = 0 if idx == 0 else 4
            pad_right = 0 if idx == len(preset_names) - 1 else 4
            btn.grid(row=0, column=idx, sticky="ew", padx=(pad_left, pad_right))
            self.preset_buttons[name] = btn

    def _build_bar_solver(self) -> None:
        """Bar 4: Panel lengkap AI Solver (algoritma, heuristik, animasi, hint, compare, batch test)."""
        self.bar_solver.grid_columnconfigure(0, weight=1)

        # Row 0: Algorithm, Heuristic, Solve/Stop, Hint
        row1 = tk.Frame(self.bar_solver, bg=theme.BG_BAR)
        row1.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        tk.Label(row1, text="Algorithm", font=theme.FONT_META, bg=theme.BG_BAR, fg=theme.TEXT_SECONDARY).pack(side="left", padx=(0, 6))
        self.cmb_algorithm = ttk.Combobox(
            row1,
            textvariable=self.var_algorithm,
            values=list(algorithms.ALGORITHMS),
            state="readonly",
            width=9,
            style="Light.TCombobox",
            font=theme.FONT_META,
        )
        self.cmb_algorithm.pack(side="left", padx=(0, 12))
        self.cmb_algorithm.bind("<<ComboboxSelected>>", self._on_algorithm_changed)

        tk.Label(row1, text="Heuristic", font=theme.FONT_META, bg=theme.BG_BAR, fg=theme.TEXT_SECONDARY).pack(side="left", padx=(0, 6))
        self.cmb_heuristic = ttk.Combobox(
            row1,
            textvariable=self.var_heuristic,
            values=list(algorithms.HEURISTICS.keys()),
            state="readonly",
            width=10,
            style="Light.TCombobox",
            font=theme.FONT_META,
        )
        self.cmb_heuristic.pack(side="left")
        self.cmb_heuristic.bind("<<ComboboxSelected>>", self._on_combobox_selected)

        self.btn_hint = _create_flat_button(row1, "Hint", self.apply_hint, pady=4)
        self.btn_hint.pack(side="right", padx=(6, 0))

        self.btn_solve = _create_flat_button(row1, "Solve", self.start_solve, variant="accent", pady=4)
        self.btn_solve.pack(side="right")

        # Row 1: Speed, Compare, Batch Test
        row2 = tk.Frame(self.bar_solver, bg=theme.BG_BAR)
        row2.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        tk.Label(row2, text="Speed", font=theme.FONT_META, bg=theme.BG_BAR, fg=theme.TEXT_SECONDARY).pack(side="left", padx=(0, 6))
        self.cmb_speed = ttk.Combobox(
            row2,
            textvariable=self.var_speed,
            values=list(_SPEED_DELAYS_MS.keys()),
            state="readonly",
            width=8,
            style="Light.TCombobox",
            font=theme.FONT_META,
        )
        self.cmb_speed.pack(side="left")
        self.cmb_speed.bind("<<ComboboxSelected>>", self._on_combobox_selected)

        self.btn_batch = _create_flat_button(row2, "Batch Test", self.open_batch_dialog, pady=4)
        self.btn_batch.pack(side="right", padx=(6, 0))

        self.btn_compare = _create_flat_button(row2, "Compare", self.open_compare_dialog, pady=4)
        self.btn_compare.pack(side="right")

        # Row 2: Telemetri status solver
        self.lbl_solver_status = tk.Label(
            self.bar_solver,
            text="Ready · Choose algorithm and press Solve",
            font=theme.FONT_META,
            bg=theme.BG_BAR,
            fg=theme.TEXT_MUTED,
            anchor="w",
        )
        self.lbl_solver_status.grid(row=2, column=0, sticky="ew")

    def _bind_events(self) -> None:
        """Mengikat event mouse pada canvas dan keyboard panah/WASD pada window."""
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        self.canvas.bind("<Motion>", self._on_canvas_motion)
        self.canvas.bind("<Leave>", self._on_canvas_leave)

        direction_bindings = {
            "<Up>": "Up",
            "<Down>": "Down",
            "<Left>": "Left",
            "<Right>": "Right",
            "w": "Up",
            "W": "Up",
            "s": "Down",
            "S": "Down",
            "a": "Left",
            "A": "Left",
            "d": "Right",
            "D": "Right",
        }
        for key, direction in direction_bindings.items():
            self.root.bind(key, lambda _event, d=direction: self._on_key_direction(d))

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _center_window(self) -> None:
        """Menempatkan jendela tepat di tengah layar."""
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = max(0, (screen_w - w) // 2)
        y = max(0, (screen_h - h) // 2)
        self.root.geometry(f"+{x}+{y}")

    # --- Logika Permainan & Timer ---

    def _start_timer(self) -> None:
        """Memulai timer per detik jika belum berjalan."""
        if self._timer_job is None:
            self._timer_job = self.root.after(1000, self._tick_timer)

    def _stop_timer(self) -> None:
        """Menghentikan timer dengan aman."""
        if self._timer_job is not None:
            self.root.after_cancel(self._timer_job)
            self._timer_job = None

    def _tick_timer(self) -> None:
        """Callback timer per detik saat game berada pada state PLAYING atau ANIMATING."""
        self._timer_job = None
        if self.fsm_state in (GameState.PLAYING, GameState.ANIMATING):
            self.elapsed_seconds += 1
            self._update_status_bar()
            self._timer_job = self.root.after(1000, self._tick_timer)

    def _cancel_solver_and_animation(self) -> None:
        """Membatalkan proses solver/animasi yang sedang berjalan secara aman."""
        self._solve_token += 1
        if self._anim_job is not None:
            self.root.after_cancel(self._anim_job)
            self._anim_job = None
        self._solution_path = []
        self._solution_index = 0
        self._last_result = None

    def _set_controls_busy(self, busy: bool, allow_stop: bool = False) -> None:
        """Mengatur status aktif/nonaktif kontrol selama solver mencari atau menganimasikan."""
        state_normal = "disabled" if busy else "normal"
        cmb_state = "disabled" if busy else "readonly"

        self.btn_shuffle.configure(state=state_normal)
        self.btn_custom.configure(state=state_normal)
        self.btn_hint.configure(state=state_normal)
        self.btn_compare.configure(state=state_normal)
        self.btn_batch.configure(state=state_normal)
        for btn in self.preset_buttons.values():
            btn.configure(state=state_normal)

        self.cmb_algorithm.configure(state=cmb_state)
        if busy:
            self.cmb_heuristic.configure(state="disabled")
        else:
            self._sync_heuristic_dropdown_state()
        self.cmb_speed.configure(state="readonly")

        if allow_stop:
            self.btn_solve.configure(text="Stop", state="normal")
            _apply_button_variant(self.btn_solve, "danger")
        else:
            self.btn_solve.configure(text="Solve", state="disabled" if busy else "normal")
            _apply_button_variant(self.btn_solve, "accent")

    def _set_solver_status(self, message: str, color: str = theme.TEXT_MUTED) -> None:
        """Memperbarui baris telemetri status solver pada Bar 4."""
        self.lbl_solver_status.configure(text=message, fg=color)

    def _sync_heuristic_dropdown_state(self) -> None:
        """Menonaktifkan pilihan heuristik jika algoritma Dijkstra dipilih."""
        if self.var_algorithm.get() == "Dijkstra":
            self.var_heuristic.set("None")
            self.cmb_heuristic.configure(state="disabled")
        else:
            if self.var_heuristic.get() not in algorithms.HEURISTICS:
                self.var_heuristic.set("Manhattan")
            self.cmb_heuristic.configure(state="readonly")

    def _on_combobox_selected(self, event=None) -> None:
        if event is not None:
            event.widget.selection_clear()

    def _on_algorithm_changed(self, event=None) -> None:
        if event is not None:
            event.widget.selection_clear()
        self._sync_heuristic_dropdown_state()

    def _apply_new_state(self, next_state: tuple[int, ...] | None) -> bool:
        """Menerapkan state baru hasil gerakan pemain dan memperbarui FSM serta UI."""
        if next_state is None or self.fsm_state in (GameState.SOLVING, GameState.ANIMATING, GameState.SOLVED):
            return False

        if self.fsm_state == GameState.IDLE:
            self.fsm_state = GameState.PLAYING
            self._start_timer()

        self.current_state = next_state
        self.moves += 1

        if puzzle.is_goal(self.current_state):
            self.fsm_state = GameState.SOLVED
            self._stop_timer()
            self._hovered_tile_idx = None

        self._refresh_all()
        return True

    def handle_tile_click(self, tile_index: int) -> bool:
        """Menangani klik pemain pada petak ke-tile_index."""
        next_state = puzzle.move_tile(self.current_state, tile_index)
        return self._apply_new_state(next_state)

    def handle_direction(self, direction: str) -> bool:
        """Menangani pergeseran berdasarkan arah ('Up', 'Down', 'Left', 'Right')."""
        next_state = puzzle.move_by_direction(self.current_state, direction)
        return self._apply_new_state(next_state)

    def load_board(self, state: tuple[int, ...], preset_name: str | None = None) -> None:
        """Memuat konfigurasi papan baru, mereset metrik dan mengembalikan FSM ke IDLE."""
        self._cancel_solver_and_animation()
        self._stop_timer()
        self.initial_state = state
        self.current_state = state
        self.active_preset = preset_name
        self.moves = 0
        self.elapsed_seconds = 0
        self._hovered_tile_idx = None
        self.fsm_state = GameState.SOLVED if puzzle.is_goal(state) else GameState.IDLE
        self._set_controls_busy(False)
        self._set_solver_status("Ready · Choose algorithm and press Solve", theme.TEXT_MUTED)
        self._refresh_all()

    def shuffle_board(self) -> None:
        """Mengacak papan dengan state yang dijamin solvable."""
        self.load_board(puzzle.generate_random_solvable(), preset_name=None)

    def reset_board(self) -> None:
        """Mengembalikan papan ke konfigurasi awal saat ini (langkah ke-0)."""
        self.load_board(self.initial_state, preset_name=self.active_preset)

    def apply_preset(self, preset_name: str) -> None:
        """Memuat salah satu papan preset dari puzzle.PRESETS."""
        if preset_name not in puzzle.PRESETS:
            return
        self.load_board(puzzle.PRESETS[preset_name], preset_name=preset_name)

    # --- AI Solver, Animasi, & Hint ---

    def _format_algo_label(self, result: algorithms.SearchResult) -> str:
        if result.algorithm == "Dijkstra":
            return "Dijkstra"
        return f"{result.algorithm} ({result.heuristic})"

    def start_solve(self) -> None:
        """Menjalankan solver AI di thread terpisah atau menghentikan animasi bila sedang berjalan."""
        if self.fsm_state == GameState.ANIMATING:
            self.stop_animation()
            return
        if self.fsm_state == GameState.SOLVING:
            return
        if self.fsm_state == GameState.SOLVED or puzzle.is_goal(self.current_state):
            self._set_solver_status("Already solved", theme.SEMANTIC_POSITIVE)
            return
        if not puzzle.is_solvable(self.current_state):
            self._set_solver_status("Unsolvable (odd inversions) · No solution exists", theme.SEMANTIC_NEGATIVE)
            return

        algo = self.var_algorithm.get()
        heur = self.var_heuristic.get()
        start_snapshot = self.current_state

        self._solve_token += 1
        token = self._solve_token
        self.fsm_state = GameState.SOLVING
        self._set_controls_busy(True, allow_stop=False)
        label = algo if algo == "Dijkstra" else f"{algo} ({heur})"
        self._set_solver_status(f"Solving with {label}...", theme.TEXT_SECONDARY)

        def worker() -> None:
            result = algorithms.run_solver(start_snapshot, algo, heur, record_tree=True)
            self.root.after(0, lambda: self._on_solve_complete(token, result))

        threading.Thread(target=worker, daemon=True).start()

    def _on_solve_complete(self, token: int, result: algorithms.SearchResult) -> None:
        """Menerima hasil pencarian solver di main thread Tkinter."""
        if token != self._solve_token:
            return

        self._last_completed_result = result
        if self._log_window is not None:
            self._log_window.update_result(result)
        if self._tree_window is not None:
            self._tree_window.update_result(result)

        if not result.solved or len(result.path) <= 1:
            self.fsm_state = GameState.PLAYING if self.moves > 0 else GameState.IDLE
            self._set_controls_busy(False)
            color = theme.SEMANTIC_POSITIVE if result.solved else theme.SEMANTIC_NEGATIVE
            self._set_solver_status(
                f"{result.status_message} · {result.explored_nodes} nodes · {result.elapsed_ms:.1f} ms",
                color,
            )
            return

        self._solution_path = result.path
        self._solution_index = 1
        self._last_result = result
        self.fsm_state = GameState.ANIMATING
        self._set_controls_busy(True, allow_stop=True)
        self._start_timer()
        self._animate_next_step()

    def _animate_next_step(self) -> None:
        """Menjalankan satu langkah animasi solusi AI menuju GOAL_STATE."""
        self._anim_job = None
        if self.fsm_state != GameState.ANIMATING or self._last_result is None:
            return

        if self._solution_index >= len(self._solution_path):
            return

        self.current_state = self._solution_path[self._solution_index]
        self.moves += 1
        current_step = self._solution_index
        total_steps = len(self._solution_path) - 1
        self._solution_index += 1

        res = self._last_result
        algo_label = self._format_algo_label(res)

        if puzzle.is_goal(self.current_state) or current_step >= total_steps:
            self.fsm_state = GameState.SOLVED
            self._stop_timer()
            self._set_controls_busy(False)
            self._set_solver_status(
                f"Solved in {res.steps} steps · {algo_label} · {res.explored_nodes} nodes · {res.elapsed_ms:.1f} ms",
                theme.SEMANTIC_POSITIVE,
            )
            if self._log_window is not None:
                self._log_window.highlight_step(current_step)
            self._refresh_all()
            return

        self._set_solver_status(
            f"Step {current_step} / {total_steps} · {algo_label} · {res.explored_nodes} nodes · {res.elapsed_ms:.1f} ms",
            theme.ACCENT_COBALT,
        )
        if self._log_window is not None:
            self._log_window.highlight_step(current_step)
        self._refresh_all()

        delay_ms = _SPEED_DELAYS_MS.get(self.var_speed.get(), 200)
        self._anim_job = self.root.after(delay_ms, self._animate_next_step)

    def stop_animation(self) -> None:
        """Menghentikan animasi solver di tengah jalan dan mengembalikan kontrol ke pemain."""
        if self._anim_job is not None:
            self.root.after_cancel(self._anim_job)
            self._anim_job = None
        self._solve_token += 1
        self._stop_timer()
        self.fsm_state = GameState.SOLVED if puzzle.is_goal(self.current_state) else (
            GameState.PLAYING if self.moves > 0 else GameState.IDLE
        )
        self._set_controls_busy(False)
        self._set_solver_status("Animation stopped", theme.TEXT_SECONDARY)

    def apply_hint(self) -> None:
        """Menjalankan A* (Manhattan) dan menerapkan tepat 1 langkah optimal sebagai petunjuk."""
        if self.fsm_state in (GameState.SOLVING, GameState.ANIMATING):
            return
        if self.fsm_state == GameState.SOLVED or puzzle.is_goal(self.current_state):
            self._set_solver_status("Already solved", theme.SEMANTIC_POSITIVE)
            return
        if not puzzle.is_solvable(self.current_state):
            self._set_solver_status("Unsolvable (odd inversions) · Hint unavailable", theme.SEMANTIC_NEGATIVE)
            return

        res = algorithms.solve_astar(self.current_state, "Manhattan")
        if res.solved and len(res.path) > 1:
            action = res.actions[0]
            remaining = res.steps - 1
            self._apply_new_state(res.path[1])
            if remaining == 0:
                self._set_solver_status(f"Hint: {action} · Solved", theme.SEMANTIC_POSITIVE)
            else:
                self._set_solver_status(
                    f"Hint: {action} ({remaining} optimal steps left)",
                    theme.ACCENT_COBALT,
                )

    # --- Event Handlers ---

    def _hit_test_tile(self, x: float, y: float) -> int | None:
        """Mencari indeks tile (0..8) yang berada di koordinat canvas (x, y)."""
        for idx, x1, y1, x2, y2 in self.tile_regions:
            if x1 <= x <= x2 and y1 <= y <= y2:
                return idx
        return None

    def _on_canvas_click(self, event: tk.Event) -> None:
        idx = self._hit_test_tile(event.x, event.y)
        if idx is not None:
            self.handle_tile_click(idx)

    def _on_canvas_motion(self, event: tk.Event) -> None:
        if self.fsm_state in (GameState.SOLVED, GameState.SOLVING, GameState.ANIMATING):
            if self._hovered_tile_idx is not None:
                self._hovered_tile_idx = None
                self.canvas.configure(cursor="")
                self._draw_board()
            return

        idx = self._hit_test_tile(event.x, event.y)
        movable_hover = idx if (idx is not None and puzzle.can_move_tile(self.current_state, idx)) else None
        self.canvas.configure(cursor="hand2" if movable_hover is not None else "")

        if movable_hover != self._hovered_tile_idx:
            self._hovered_tile_idx = movable_hover
            self._draw_board()

    def _on_canvas_leave(self, _event: tk.Event) -> None:
        self.canvas.configure(cursor="")
        if self._hovered_tile_idx is not None:
            self._hovered_tile_idx = None
            self._draw_board()

    def _on_key_direction(self, direction: str) -> None:
        if self._modal_open:
            return
        self.handle_direction(direction)

    def open_log_window(self) -> None:
        """Membuka jendela AI Path Log (Terminal / GUI) atau memfokuskannya bila sudah terbuka."""
        if self._log_window is not None:
            self._log_window.focus()
            return
        self._log_window = PathLogWindow(
            self.root,
            initial_result=self._last_completed_result,
            on_close=self._on_log_window_closed,
        )

    def _on_log_window_closed(self) -> None:
        self._log_window = None

    def open_tree_window(self) -> None:
        """Membuka jendela Search Tree GUI atau memfokuskannya bila sudah terbuka."""
        if self._tree_window is not None:
            self._tree_window.focus()
            return
        self._tree_window = SearchTreeWindow(
            self.root,
            initial_result=self._last_completed_result,
            on_close=self._on_tree_window_closed,
        )

    def _on_tree_window_closed(self) -> None:
        self._tree_window = None

    def _on_close(self) -> None:
        self._cancel_solver_and_animation()
        self._stop_timer()
        if self._log_window is not None:
            self._log_window.close()
        if self._tree_window is not None:
            self._tree_window.close()
        self.root.destroy()

    # --- Rendering UI ---

    def _refresh_all(self) -> None:
        self._draw_board()
        self._update_status_bar()
        self._update_preset_chips()

    def _draw_board(self) -> None:
        """Menggambar ulang seluruh papan 3x3 pada canvas."""
        self.canvas.delete("all")
        self.tile_regions.clear()

        draw_rounded_rect(
            self.canvas,
            1,
            1,
            theme.BOARD_SIZE - 1,
            theme.BOARD_SIZE - 1,
            theme.RADIUS_TRAY,
            fill=theme.BG_TRAY,
            outline=theme.BORDER_HAIRLINE,
            width=1,
        )

        is_complete = self.fsm_state == GameState.SOLVED

        for idx, value in enumerate(self.current_state):
            if value == 0:
                continue

            row, col = divmod(idx, puzzle.GRID_SIZE)
            x1 = theme.BOARD_PAD + col * (theme.TILE_SIZE + theme.TILE_GAP)
            y1 = theme.BOARD_PAD + row * (theme.TILE_SIZE + theme.TILE_GAP)
            x2 = x1 + theme.TILE_SIZE
            y2 = y1 + theme.TILE_SIZE

            self.tile_regions.append((idx, x1, y1, x2, y2))

            is_hovered = idx == self._hovered_tile_idx
            is_home = value == idx + 1

            if is_complete:
                tile_fill = theme.BG_TILE_SOLVED
                tile_border = theme.SEMANTIC_POSITIVE
            elif is_hovered:
                tile_fill = theme.BG_TILE_HOVER
                tile_border = theme.BORDER_HOVER
            else:
                tile_fill = theme.BG_TILE
                tile_border = theme.BORDER_HAIRLINE

            draw_rounded_rect(
                self.canvas,
                x1,
                y1 + 2,
                x2,
                y2 + 2,
                theme.RADIUS_TILE,
                fill=theme.BORDER_TILE_SHADOW,
                outline="",
            )

            draw_rounded_rect(
                self.canvas,
                x1,
                y1,
                x2,
                y2,
                theme.RADIUS_TILE,
                fill=tile_fill,
                outline=tile_border,
                width=1,
            )

            self.canvas.create_text(
                (x1 + x2) / 2,
                (y1 + y2) / 2,
                text=str(value),
                font=theme.FONT_TILE,
                fill=theme.TEXT_PRIMARY,
            )

            if is_home:
                dot_x2 = x2 - 10
                dot_y1 = y1 + 10
                self.canvas.create_oval(
                    dot_x2 - 6,
                    dot_y1,
                    dot_x2,
                    dot_y1 + 6,
                    fill=theme.SEMANTIC_POSITIVE,
                    outline="",
                )

    def _update_status_bar(self) -> None:
        """Memperbarui counter langkah, timer mm:ss, dan indikator solvability."""
        self.lbl_moves.configure(text=str(self.moves))

        minutes, seconds = divmod(self.elapsed_seconds, 60)
        self.lbl_time.configure(text=f"{minutes:02d}:{seconds:02d}")

        if self.fsm_state == GameState.SOLVED:
            self.lbl_solvability.configure(text="Solved", fg=theme.SEMANTIC_POSITIVE)
        else:
            inv = puzzle.count_inversions(self.current_state)
            if inv % 2 == 0:
                self.lbl_solvability.configure(
                    text=f"Solvable · Inv {inv}",
                    fg=theme.SEMANTIC_POSITIVE,
                )
            else:
                self.lbl_solvability.configure(
                    text=f"Unsolvable · Inv {inv}",
                    fg=theme.SEMANTIC_NEGATIVE,
                )

    def _update_preset_chips(self) -> None:
        """Menyorot tombol preset yang sedang aktif."""
        for name, btn in self.preset_buttons.items():
            is_active = name == self.active_preset
            btn._is_active_chip = is_active  # type: ignore[attr-defined]
            if is_active:
                btn.configure(
                    bg=theme.BG_BTN_ACTIVE,
                    fg=theme.TEXT_ON_PRIMARY,
                    activebackground=theme.BG_BTN_ACTIVE,
                    activeforeground=theme.TEXT_ON_PRIMARY,
                    highlightbackground=theme.BG_BTN_ACTIVE,
                    highlightcolor=theme.BG_BTN_ACTIVE,
                )
            else:
                btn.configure(
                    bg=theme.BG_BTN_SECONDARY,
                    fg=theme.TEXT_PRIMARY,
                    activebackground=theme.BG_BTN_SECONDARY_HOVER,
                    activeforeground=theme.TEXT_PRIMARY,
                    highlightbackground=theme.BORDER_HAIRLINE,
                    highlightcolor=theme.BORDER_HAIRLINE,
                )

    # --- Dialog Modal ---

    def _position_modal_center(self, dialog: tk.Toplevel) -> None:
        """Menempatkan modal tepat di tengah window utama."""
        dialog.update_idletasks()
        px = self.root.winfo_x() + (self.root.winfo_width() - dialog.winfo_width()) // 2
        py = self.root.winfo_y() + (self.root.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{max(0, px)}+{max(0, py)}")

    def open_custom_dialog(self) -> None:
        """Membuka dialog modal 3x3 untuk memasukkan susunan papan kustom."""
        if self._modal_open or self.fsm_state in (GameState.SOLVING, GameState.ANIMATING):
            return
        self._modal_open = True

        dialog = tk.Toplevel(self.root)
        dialog.title("Custom Board")
        dialog.configure(bg=theme.BG_WINDOW)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        frame = tk.Frame(dialog, bg=theme.BG_WINDOW, padx=24, pady=20)
        frame.pack()

        tk.Label(
            frame,
            text="Custom Board (0 = blank)",
            font=theme.FONT_BODY,
            bg=theme.BG_WINDOW,
            fg=theme.TEXT_PRIMARY,
        ).pack(anchor="w", pady=(0, 12))

        grid_frame = tk.Frame(frame, bg=theme.BG_TRAY, padx=8, pady=8)
        grid_frame.pack()

        vars_list: list[tk.StringVar] = []
        entries: list[tk.Entry] = []

        for idx in range(9):
            r, c = divmod(idx, puzzle.GRID_SIZE)
            var = tk.StringVar(value=str(self.current_state[idx]))
            vars_list.append(var)

            entry = tk.Entry(
                grid_frame,
                textvariable=var,
                width=3,
                justify="center",
                font=("Segoe UI Semibold", 16),
                bg=theme.BG_WINDOW,
                fg=theme.TEXT_PRIMARY,
                relief="flat",
                highlightthickness=1,
                highlightbackground=theme.BORDER_HAIRLINE,
                highlightcolor=theme.TEXT_PRIMARY,
            )
            entry.grid(row=r, column=c, padx=4, pady=4, ipady=6)
            entries.append(entry)

        lbl_feedback = tk.Label(
            frame,
            text="",
            font=theme.FONT_META,
            bg=theme.BG_WINDOW,
            fg=theme.TEXT_MUTED,
        )
        lbl_feedback.pack(pady=(12, 12))

        btn_row = tk.Frame(frame, bg=theme.BG_WINDOW)
        btn_row.pack(fill="x")
        btn_row.columnconfigure(0, weight=1, uniform="modal")
        btn_row.columnconfigure(1, weight=1, uniform="modal")

        parsed_holder: list[tuple[int, ...] | None] = [None]

        def validate_inputs(*_args) -> None:
            raw_tokens = [v.get().strip() for v in vars_list]
            try:
                candidate = tuple(int(tok) for tok in raw_tokens)
            except ValueError:
                parsed_holder[0] = None
                lbl_feedback.configure(text="Enter each digit 0-8 once", fg=theme.SEMANTIC_NEGATIVE)
                btn_apply.configure(state="disabled")
                return

            if not puzzle.is_valid_state(candidate):
                parsed_holder[0] = None
                lbl_feedback.configure(text="Enter each digit 0-8 once", fg=theme.SEMANTIC_NEGATIVE)
                btn_apply.configure(state="disabled")
                return

            parsed_holder[0] = candidate
            inv = puzzle.count_inversions(candidate)
            if inv % 2 == 0:
                lbl_feedback.configure(text=f"Valid · Solvable (Inv: {inv})", fg=theme.SEMANTIC_POSITIVE)
            else:
                lbl_feedback.configure(text=f"Valid · Unsolvable (Inv: {inv})", fg=theme.SEMANTIC_NEGATIVE)
            btn_apply.configure(state="normal")

        def close_dialog() -> None:
            self._modal_open = False
            dialog.destroy()

        def apply_custom() -> None:
            if parsed_holder[0] is not None:
                self.load_board(parsed_holder[0], preset_name=None)
                close_dialog()

        btn_cancel = _create_flat_button(btn_row, "Cancel", close_dialog)
        btn_cancel.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        btn_apply = _create_flat_button(btn_row, "Apply", apply_custom, variant="primary")
        btn_apply.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        for var in vars_list:
            var.trace_add("write", validate_inputs)

        validate_inputs()
        dialog.protocol("WM_DELETE_WINDOW", close_dialog)
        self._position_modal_center(dialog)
        entries[0].focus_set()

    def open_compare_dialog(self) -> None:
        """Membuka modal perbandingan A*, GBFS, dan Dijkstra pada papan saat ini."""
        if self._modal_open or self.fsm_state in (GameState.SOLVING, GameState.ANIMATING):
            return
        self._modal_open = True

        dialog = tk.Toplevel(self.root)
        dialog.title("Compare Algorithms")
        dialog.configure(bg=theme.BG_WINDOW)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        frame = tk.Frame(dialog, bg=theme.BG_WINDOW, padx=24, pady=20)
        frame.pack()

        inv = puzzle.count_inversions(self.current_state)
        solvable_text = "Solvable" if inv % 2 == 0 else "Unsolvable"
        solvable_color = theme.SEMANTIC_POSITIVE if inv % 2 == 0 else theme.SEMANTIC_NEGATIVE

        header = tk.Frame(frame, bg=theme.BG_WINDOW)
        header.pack(fill="x", pady=(0, 12))
        tk.Label(
            header,
            text="Algorithm Benchmark on Current Board",
            font=theme.FONT_BODY,
            bg=theme.BG_WINDOW,
            fg=theme.TEXT_PRIMARY,
        ).pack(side="left")
        tk.Label(
            header,
            text=f"{solvable_text} · Inv {inv}",
            font=theme.FONT_META,
            bg=theme.BG_WINDOW,
            fg=solvable_color,
        ).pack(side="right", padx=(24, 0))

        table = tk.Frame(
            frame,
            bg=theme.BG_WINDOW,
            highlightthickness=1,
            highlightbackground=theme.BORDER_HAIRLINE,
        )
        table.pack(fill="x")

        headers = ["Algorithm", "Heuristic", "Steps", "Nodes", "Time (ms)", "Result"]
        widths = [11, 11, 7, 10, 11, 18]
        for col, (title, w) in enumerate(zip(headers, widths)):
            anchor = "w" if col in (0, 1, 5) else "e"
            tk.Label(
                table,
                text=title,
                width=w,
                anchor=anchor,
                font=theme.FONT_BTN,
                bg=theme.BG_BAR,
                fg=theme.TEXT_SECONDARY,
                padx=8,
                pady=7,
            ).grid(row=0, column=col, sticky="ew")

        lbl_status = tk.Label(
            frame,
            text="Running all 5 solver configurations...",
            font=theme.FONT_META,
            bg=theme.BG_WINDOW,
            fg=theme.TEXT_MUTED,
            anchor="w",
        )
        lbl_status.pack(fill="x", pady=(12, 12))

        closed_flag = [False]

        def close_dialog() -> None:
            closed_flag[0] = True
            self._modal_open = False
            dialog.destroy()

        btn_close = _create_flat_button(frame, "Close", close_dialog)
        btn_close.pack(anchor="e")

        dialog.protocol("WM_DELETE_WINDOW", close_dialog)
        self._position_modal_center(dialog)

        snapshot = self.current_state

        def worker() -> None:
            results = algorithms.compare_algorithms(snapshot)
            dialog.after(0, lambda: render_results(results))

        def render_results(results: list[algorithms.SearchResult]) -> None:
            if closed_flag[0]:
                return
            for row_idx, res in enumerate(results, start=1):
                is_best = res.solved and res.algorithm == "A*" and res.heuristic == "Manhattan"
                row_bg = theme.BG_HIGHLIGHT_ROW if is_best else theme.BG_WINDOW
                steps_txt = str(res.steps) if res.solved else "-"
                nodes_txt = f"{res.explored_nodes:,}"
                time_txt = f"{res.elapsed_ms:.2f}"
                status_color = theme.SEMANTIC_POSITIVE if res.solved else theme.SEMANTIC_NEGATIVE

                cells = [
                    (res.algorithm, theme.FONT_META, theme.TEXT_PRIMARY, "w"),
                    (res.heuristic, theme.FONT_META, theme.TEXT_SECONDARY, "w"),
                    (steps_txt, theme.FONT_MONO, theme.TEXT_PRIMARY, "e"),
                    (nodes_txt, theme.FONT_MONO, theme.TEXT_PRIMARY, "e"),
                    (time_txt, theme.FONT_MONO, theme.TEXT_PRIMARY, "e"),
                    (res.status_message, theme.FONT_META, status_color, "w"),
                ]
                for col, (text_val, fnt, fg_col, anchor) in enumerate(cells):
                    tk.Label(
                        table,
                        text=text_val,
                        width=widths[col],
                        anchor=anchor,
                        font=fnt,
                        bg=row_bg,
                        fg=fg_col,
                        padx=8,
                        pady=6,
                    ).grid(row=row_idx, column=col, sticky="ew")

            if inv % 2 != 0:
                lbl_status.configure(
                    text="Odd inversion count detected immediately before search",
                    fg=theme.SEMANTIC_NEGATIVE,
                )
            else:
                lbl_status.configure(
                    text="A* (Manhattan) finds the optimal shortest path with minimal explored nodes",
                    fg=theme.TEXT_SECONDARY,
                )
            self._position_modal_center(dialog)

        threading.Thread(target=worker, daemon=True).start()

    def open_batch_dialog(self) -> None:
        """Membuka modal Batch Test untuk menguji N puzzle acak solvable (Poin B)."""
        if self._modal_open or self.fsm_state in (GameState.SOLVING, GameState.ANIMATING):
            return
        self._modal_open = True

        dialog = tk.Toplevel(self.root)
        dialog.title("Batch Solvability Test")
        dialog.configure(bg=theme.BG_WINDOW)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        frame = tk.Frame(dialog, bg=theme.BG_WINDOW, padx=24, pady=20)
        frame.pack()

        tk.Label(
            frame,
            text=f"State space: {puzzle.TOTAL_STATES:,} total · {puzzle.SOLVABLE_STATES:,} solvable (50%)",
            font=theme.FONT_META,
            bg=theme.BG_BAR,
            fg=theme.TEXT_SECONDARY,
            highlightthickness=1,
            highlightbackground=theme.BORDER_HAIRLINE,
            padx=12,
            pady=8,
        ).pack(fill="x", pady=(0, 12))

        ctrl_row = tk.Frame(frame, bg=theme.BG_WINDOW)
        ctrl_row.pack(fill="x", pady=(0, 14))

        var_cases = tk.StringVar(value="25")
        var_algo = tk.StringVar(value="A*")

        tk.Label(ctrl_row, text="Cases", font=theme.FONT_META, bg=theme.BG_WINDOW, fg=theme.TEXT_SECONDARY).pack(side="left", padx=(0, 6))
        cmb_cases = ttk.Combobox(
            ctrl_row,
            textvariable=var_cases,
            values=["10", "25", "50", "100"],
            state="readonly",
            width=6,
            style="Light.TCombobox",
            font=theme.FONT_META,
        )
        cmb_cases.pack(side="left", padx=(0, 12))

        tk.Label(ctrl_row, text="Algorithm", font=theme.FONT_META, bg=theme.BG_WINDOW, fg=theme.TEXT_SECONDARY).pack(side="left", padx=(0, 6))
        cmb_algo = ttk.Combobox(
            ctrl_row,
            textvariable=var_algo,
            values=["A*", "GBFS"],
            state="readonly",
            width=8,
            style="Light.TCombobox",
            font=theme.FONT_META,
        )
        cmb_algo.pack(side="left", padx=(0, 16))

        summary_card = tk.Frame(
            frame,
            bg=theme.BG_BAR,
            highlightthickness=1,
            highlightbackground=theme.BORDER_HAIRLINE,
            padx=14,
            pady=12,
        )
        summary_card.pack(fill="x", pady=(0, 12))
        summary_card.grid_columnconfigure(1, weight=1)

        metric_labels: dict[str, tk.Label] = {}
        metric_rows = [
            ("Solved", "solved"),
            ("Avg Steps", "avg_steps"),
            ("Min / Max Steps", "minmax"),
            ("Avg Explored Nodes", "avg_nodes"),
            ("Avg Time", "avg_time"),
            ("Total Time", "total_time"),
        ]
        for r_idx, (title, key) in enumerate(metric_rows):
            tk.Label(
                summary_card,
                text=title,
                font=theme.FONT_META,
                bg=theme.BG_BAR,
                fg=theme.TEXT_SECONDARY,
                anchor="w",
            ).grid(row=r_idx, column=0, sticky="w", pady=3)
            val_lbl = tk.Label(
                summary_card,
                text="-",
                font=theme.FONT_MONO,
                bg=theme.BG_BAR,
                fg=theme.TEXT_PRIMARY,
                anchor="e",
            )
            val_lbl.grid(row=r_idx, column=1, sticky="e", padx=(24, 0), pady=3)
            metric_labels[key] = val_lbl

        lbl_progress = tk.Label(
            frame,
            text="Select sample size and press Run Test",
            font=theme.FONT_META,
            bg=theme.BG_WINDOW,
            fg=theme.TEXT_MUTED,
            anchor="w",
        )
        lbl_progress.pack(fill="x", pady=(0, 12))

        closed_flag = [False]
        running_flag = [False]

        def close_dialog() -> None:
            closed_flag[0] = True
            self._modal_open = False
            dialog.destroy()

        def start_batch() -> None:
            if running_flag[0]:
                return
            running_flag[0] = True
            n_cases = int(var_cases.get())
            algo_name = var_algo.get()

            btn_run.configure(state="disabled")
            cmb_cases.configure(state="disabled")
            cmb_algo.configure(state="disabled")
            lbl_progress.configure(text=f"Testing 0 / {n_cases}...", fg=theme.ACCENT_COBALT)

            def on_progress(done: int, total: int) -> None:
                if not closed_flag[0]:
                    dialog.after(0, lambda d=done, t=total: lbl_progress.configure(text=f"Testing {d} / {t}..."))

            def worker() -> None:
                summary = algorithms.run_batch_test(
                    num_cases=n_cases,
                    algorithm=algo_name,
                    heuristic_name="Manhattan",
                    progress_callback=on_progress,
                )
                if not closed_flag[0]:
                    dialog.after(0, lambda: finish_batch(summary))

            def finish_batch(summary: algorithms.BatchTestSummary) -> None:
                if closed_flag[0]:
                    return
                running_flag[0] = False
                pct = (summary.solved_cases / summary.total_cases) * 100.0
                metric_labels["solved"].configure(
                    text=f"{summary.solved_cases} / {summary.total_cases} ({pct:.0f}%)",
                    fg=theme.SEMANTIC_POSITIVE if summary.solved_cases == summary.total_cases else theme.SEMANTIC_NEGATIVE,
                )
                metric_labels["avg_steps"].configure(text=f"{summary.avg_steps:.1f}")
                metric_labels["minmax"].configure(text=f"{summary.min_steps} / {summary.max_steps}")
                metric_labels["avg_nodes"].configure(text=f"{summary.avg_explored:,.1f}")
                metric_labels["avg_time"].configure(text=f"{summary.avg_time_ms:.2f} ms")
                metric_labels["total_time"].configure(text=f"{summary.total_time_ms:.1f} ms")

                lbl_progress.configure(
                    text=f"Completed {summary.total_cases} random solvable puzzles with {summary.algorithm} ({summary.heuristic})",
                    fg=theme.SEMANTIC_POSITIVE,
                )
                btn_run.configure(state="normal")
                cmb_cases.configure(state="readonly")
                cmb_algo.configure(state="readonly")

            threading.Thread(target=worker, daemon=True).start()

        btn_run = _create_flat_button(ctrl_row, "Run Test", start_batch, variant="accent", pady=4)
        btn_run.pack(side="right")

        btn_close = _create_flat_button(frame, "Close", close_dialog)
        btn_close.pack(anchor="e")

        dialog.protocol("WM_DELETE_WINDOW", close_dialog)
        self._position_modal_center(dialog)
