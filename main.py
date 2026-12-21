"""
Titik masuk utama (entry point) aplikasi 8-Puzzle CIE725.
"""

import ctypes
import tkinter as tk

from gui import EightPuzzleApp


def _enable_windows_dpi_awareness() -> None:
    """Mengaktifkan DPI awareness pada Windows agar teks dan Canvas Tkinter tajam."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main() -> None:
    """Menjalankan jendela utama aplikasi 8-Puzzle."""
    _enable_windows_dpi_awareness()
    root = tk.Tk()
    EightPuzzleApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
