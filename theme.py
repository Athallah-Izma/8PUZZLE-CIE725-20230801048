"""
Konfigurasi token desain visual (tema, warna, tipografi, dan ukuran) untuk aplikasi 8-Puzzle.

Menggunakan palet putih terang (Light Graphite) untuk GUI utama serta palet gelap tenang
(Dark Graphite) khusus untuk mode Terminal pada jendela AI Path Log.
"""

# --- Palet Warna GUI Utama (Bright White + Light Graphite Ramp) ---
BG_WINDOW = "#FFFFFF"
BG_TRAY = "#F4F4F5"
BG_TILE = "#FFFFFF"
BG_TILE_HOVER = "#FAFAFA"
BG_TILE_SOLVED = "#F0FDF4"
BG_TILE_MOVED = "#DBEAFE"
BG_BAR = "#FAFAFA"
BG_HIGHLIGHT_ROW = "#F0FDF4"

BG_BTN_SECONDARY = "#FFFFFF"
BG_BTN_SECONDARY_HOVER = "#F4F4F5"
BG_BTN_PRIMARY = "#171717"
BG_BTN_PRIMARY_HOVER = "#262626"
BG_BTN_ACTIVE = "#171717"

BORDER_HAIRLINE = "#E4E4E7"
BORDER_TILE_SHADOW = "#D4D4D8"
BORDER_HOVER = "#A1A1AA"

TEXT_PRIMARY = "#171717"
TEXT_SECONDARY = "#525252"
TEXT_MUTED = "#737373"
TEXT_ON_PRIMARY = "#FFFFFF"

SEMANTIC_POSITIVE = "#16A34A"
SEMANTIC_NEGATIVE = "#DC2626"
SEMANTIC_NEGATIVE_HOVER = "#B91C1C"

ACCENT_COBALT = "#2563EB"
ACCENT_COBALT_HOVER = "#1D4ED8"

# --- Palet Mode Terminal (Dark Graphite Ramp) ---
BG_TERM = "#141415"
BG_TERM_BAR = "#19191B"
BG_TERM_ACTIVE = "#232325"
FG_TERM = "#EDEDED"
FG_TERM_MUTED = "#85858B"
FG_TERM_GREEN = "#4CC38A"
FG_TERM_BLUE = "#60A5FA"
FG_TERM_AMBER = "#FBBF24"

# --- Palet Search Tree Node ---
BG_NODE_SOLUTION = "#EFF6FF"
BG_NODE_GOAL = "#F0FDF4"
BG_NODE_START = "#FAFAFA"

# --- Geometri & Skala Spasi (kelipatan 4px) ---
PAD_WINDOW_X = 36
PAD_WINDOW_Y = 24

PANEL_WIDTH = 560
BOARD_SIZE = 388
SIDE_GUTTER = (PANEL_WIDTH - BOARD_SIZE) // 2  # 86px simetris di kiri & kanan papan
BOARD_PAD = 12
TILE_GAP = 8
TILE_SIZE = 116  # 12*2 + 116*3 + 8*2 = 388

RADIUS_TRAY = 20
RADIUS_TILE = 8  # Nested radius: 20 - 12 = 8
RADIUS_BAR = 8
RADIUS_BTN = 6

GAP_HEADER_TO_BOARD = 14
GAP_BOARD_TO_BARS = 18
GAP_BETWEEN_BARS = 10
GAP_BARS_TO_FOOTER = 12

# --- Tipografi ---
FONT_TITLE = ("Segoe UI Semibold", 15)
FONT_BODY = ("Segoe UI", 10)
FONT_BTN = ("Segoe UI Semibold", 9)
FONT_META = ("Segoe UI", 9)
FONT_MONO = ("Consolas", 10)
FONT_MONO_SM = ("Consolas", 9)
FONT_TILE = ("Segoe UI Semibold", 28)
