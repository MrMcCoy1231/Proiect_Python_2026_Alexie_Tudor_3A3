"""Entry point: python main.py"""

import ctypes

from gui import KanbanApp


def main():
    # Sharp (not blurry) text on Windows screens with scaling > 100%.
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass  # not on Windows

    app = KanbanApp()
    app.mainloop()


if __name__ == "__main__":
    main()
