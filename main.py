"""Entry point: python main.py"""

import ctypes
import sqlite3
from tkinter import messagebox

from gui import KanbanApp


def main():
    # Sharp (not blurry) text on Windows screens with scaling > 100%.
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass  # not on Windows

    try:
        app = KanbanApp()
    except sqlite3.Error as error:
        messagebox.showerror("Database error", f"Could not open the database:\n{error}")
        return
    app.mainloop()


if __name__ == "__main__":
    main()
