"""Tkinter window for the Kanban board."""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

import database as db

# (status stored in the database, title shown in the GUI)
COLUMNS = [
    ("todo", "To Do"),
    ("in_progress", "In Progress"),
    ("done", "Done"),
]


class KanbanApp(tk.Tk):
    def __init__(self, db_file=db.DB_FILE):
        super().__init__()
        self.title("Kanban Board")
        self.geometry("900x550")
        self.minsize(700, 450)

        self.conn = db.connect(db_file)
        db.init_db(self.conn)
        self.board_id = db.get_board_id(self.conn)

        # For every column: its Listbox and the task ids in the same order
        # as the rows of the Listbox (row index -> task id).
        self.listboxes = {}
        self.task_ids = {}

        self._build_columns()
        self._build_form()
        self.refresh()

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------------------------------------------------ layout

    def _build_columns(self):
        board = ttk.Frame(self, padding=10)
        board.pack(fill="both", expand=True)

        for index, (status, title) in enumerate(COLUMNS):
            board.columnconfigure(index, weight=1)
            frame = ttk.LabelFrame(board, text=title, padding=5)
            frame.grid(row=0, column=index, sticky="nsew", padx=5)

            listbox = tk.Listbox(frame, font=("Segoe UI", 11), activestyle="none",
                                 exportselection=False)
            listbox.pack(fill="both", expand=True)

            self.listboxes[status] = listbox
            self.task_ids[status] = []
        board.rowconfigure(0, weight=1)

    def _build_form(self):
        form = ttk.LabelFrame(self, text="Task", padding=10)
        form.pack(fill="x", padx=15, pady=(0, 15))
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Title:").grid(row=0, column=0, sticky="w")
        self.title_entry = ttk.Entry(form)
        self.title_entry.grid(row=0, column=1, sticky="ew", pady=2)

        ttk.Label(form, text="Description:").grid(row=1, column=0, sticky="nw")
        self.description_text = tk.Text(form, height=3, font=("Segoe UI", 10))
        self.description_text.grid(row=1, column=1, sticky="ew", pady=2)

        buttons = ttk.Frame(form)
        buttons.grid(row=2, column=1, sticky="w", pady=(5, 0))
        ttk.Button(buttons, text="Add", command=self.add_task).pack(side="left")

    # ----------------------------------------------------------------- actions

    def add_task(self):
        title = self.title_entry.get()
        description = self.description_text.get("1.0", "end").strip()
        try:
            db.create_task(self.conn, self.board_id, title, description)
        except db.ValidationError as error:
            messagebox.showwarning("Invalid input", str(error))
            return
        except sqlite3.Error as error:
            messagebox.showerror("Database error", str(error))
            return
        self.clear_form()
        self.refresh()

    def clear_form(self):
        self.title_entry.delete(0, "end")
        self.description_text.delete("1.0", "end")

    def refresh(self):
        """Reload all tasks from the database and redraw the columns."""
        for status, _ in COLUMNS:
            self.listboxes[status].delete(0, "end")
            self.task_ids[status] = []

        try:
            tasks = db.get_tasks(self.conn, self.board_id)
        except sqlite3.Error as error:
            messagebox.showerror("Database error", str(error))
            return

        for task in tasks:
            self.listboxes[task["status"]].insert("end", task["title"])
            self.task_ids[task["status"]].append(task["id"])

    def on_close(self):
        self.conn.close()
        self.destroy()
