"""Tkinter window for the Kanban board."""

import sqlite3
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import database as db

# (status stored in the database, title shown in the GUI)
COLUMNS = [
    ("todo", "To Do"),
    ("in_progress", "In Progress"),
    ("done", "Done"),
]

PRIORITY_NAMES = {1: "Low", 2: "Medium", 3: "High"}
PRIORITY_BY_NAME = {name: value for value, name in PRIORITY_NAMES.items()}

# Text in the "Sort by" box -> sort option of database.get_tasks()
SORT_OPTIONS = {"Creation date": "date", "Priority": "priority"}


class KanbanApp(tk.Tk):
    def __init__(self, db_file=db.DB_FILE):
        super().__init__()
        self.title("Kanban Board")
        self.geometry("1000x600")
        self.minsize(900, 500)

        self.conn = db.connect(db_file)
        db.init_db(self.conn)
        self.board_id = db.get_board_id(self.conn)
        self.boards = {}               # board name -> board id
        self.selected_task_id = None   # task currently loaded in the form

        # For every column: its Listbox and the task ids in the same order
        # as the rows of the Listbox (row index -> task id).
        self.listboxes = {}
        self.task_ids = {}

        self._build_toolbar()
        self._build_columns()
        self._build_form()
        self.load_boards()
        self.refresh()

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------------------------------------------------ layout

    def _build_toolbar(self):
        bar = ttk.Frame(self, padding=(15, 10, 15, 0))
        bar.pack(fill="x")

        ttk.Label(bar, text="Board:").pack(side="left")
        self.board_var = tk.StringVar()
        self.board_combo = ttk.Combobox(bar, textvariable=self.board_var,
                                        state="readonly", width=20)
        self.board_combo.pack(side="left", padx=5)
        self.board_combo.bind("<<ComboboxSelected>>", self.on_board_selected)
        ttk.Button(bar, text="New board", command=self.add_board).pack(side="left")

        # Packed from the right: Sort box, then Search box.
        self.sort_var = tk.StringVar(value="Creation date")
        sort_combo = ttk.Combobox(bar, textvariable=self.sort_var, values=list(SORT_OPTIONS),
                                  state="readonly", width=14)
        sort_combo.pack(side="right")
        sort_combo.bind("<<ComboboxSelected>>", lambda event: self.refresh())
        ttk.Label(bar, text="Sort by:").pack(side="right", padx=(20, 5))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.refresh())  # filter while typing
        ttk.Entry(bar, textvariable=self.search_var, width=25).pack(side="right")
        ttk.Label(bar, text="Search:").pack(side="right", padx=(0, 5))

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
            listbox.bind("<<ListboxSelect>>",
                         lambda event, s=status: self.on_task_selected(s))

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

        ttk.Label(form, text="Priority:").grid(row=0, column=2, sticky="w", padx=(15, 5))
        self.priority_var = tk.StringVar(value=PRIORITY_NAMES[db.DEFAULT_PRIORITY])
        ttk.Combobox(form, textvariable=self.priority_var, values=list(PRIORITY_BY_NAME),
                     state="readonly", width=10).grid(row=0, column=3, sticky="w")

        ttk.Label(form, text="Description:").grid(row=1, column=0, sticky="nw")
        self.description_text = tk.Text(form, height=3, font=("Segoe UI", 10))
        self.description_text.grid(row=1, column=1, columnspan=3, sticky="ew", pady=2)

        self.created_label = ttk.Label(form, text="", foreground="gray")
        self.created_label.grid(row=2, column=1, sticky="w")

        buttons = ttk.Frame(form)
        buttons.grid(row=3, column=1, columnspan=3, sticky="ew", pady=(5, 0))
        ttk.Button(buttons, text="Add", command=self.add_task).pack(side="left")
        ttk.Button(buttons, text="Save changes", command=self.save_task).pack(side="left", padx=5)
        ttk.Button(buttons, text="Delete", command=self.delete_task).pack(side="left")
        ttk.Button(buttons, text="Clear", command=self.clear_form).pack(side="left", padx=5)

        # Move buttons, right side (added in reverse order because of side="right").
        for status, title in reversed(COLUMNS):
            ttk.Button(buttons, text=f"Move to {title}",
                       command=lambda s=status: self.move_task(s)).pack(side="right", padx=(5, 0))

    # ------------------------------------------------------------------ boards

    def load_boards(self):
        """Fill the board selector and make sure a valid board is selected."""
        ok, boards = self._db_call(db.get_boards)
        if not ok:
            return
        self.boards = {board["name"]: board["id"] for board in boards}
        self.board_combo["values"] = list(self.boards)

        if self.board_id not in self.boards.values():
            self.board_id = next(iter(self.boards.values()), None)
        for name, board_id in self.boards.items():
            if board_id == self.board_id:
                self.board_var.set(name)

    def on_board_selected(self, event=None):
        self.board_id = self.boards[self.board_var.get()]
        self.clear_form()
        self.refresh()

    def add_board(self):
        name = simpledialog.askstring("New board", "Board name:", parent=self)
        if name is None:  # the user pressed Cancel
            return
        ok, board_id = self._db_call(db.create_board, name)
        if ok:
            self.board_id = board_id
            self.load_boards()
            self.clear_form()
            self.refresh()

    # ------------------------------------------------------------------- tasks

    def refresh(self):
        """Reload the tasks of the current board and redraw the columns."""
        for status, _ in COLUMNS:
            self.listboxes[status].delete(0, "end")
            self.task_ids[status] = []

        try:
            tasks = db.get_tasks(self.conn, self.board_id, self.search_var.get(),
                                 SORT_OPTIONS[self.sort_var.get()])
        except db.BoardNotFoundError as error:
            messagebox.showerror("Missing board",
                                 f"{error}\nSwitching to the '{db.DEFAULT_BOARD}' board.",
                                 parent=self)
            self._switch_to_default_board()
            return
        except sqlite3.Error as error:
            messagebox.showerror("Database error", str(error), parent=self)
            return

        for task in tasks:
            listbox = self.listboxes[task["status"]]
            priority = PRIORITY_NAMES[task["priority"]]
            listbox.insert("end", f"[{priority[0]}] {task['title']}")
            self.task_ids[task["status"]].append(task["id"])
            if task["id"] == self.selected_task_id:  # keep the selection after a refresh
                listbox.selection_set("end")
                listbox.see("end")

    def on_task_selected(self, status):
        """Load the clicked task into the form."""
        selection = self.listboxes[status].curselection()
        if not selection:
            return
        # Only one task can be selected in the whole board.
        for other_status, listbox in self.listboxes.items():
            if other_status != status:
                listbox.selection_clear(0, "end")

        task_id = self.task_ids[status][selection[0]]
        ok, task = self._db_call(db.get_task, task_id)
        if not ok:
            return
        if task is None:
            self._task_missing()
            return

        self.selected_task_id = task_id
        self.title_entry.delete(0, "end")
        self.title_entry.insert(0, task["title"])
        self.description_text.delete("1.0", "end")
        self.description_text.insert("1.0", task["description"])
        self.priority_var.set(PRIORITY_NAMES[task["priority"]])
        self.created_label.config(text=f"Created: {task['created_at'].replace('T', ' ')}")

    def add_task(self):
        title, description, priority = self._form_values()
        ok, _ = self._db_call(db.create_task, self.board_id, title, description, priority)
        if ok:
            self.clear_form()
            self.refresh()

    def save_task(self):
        if not self._has_selection():
            return
        title, description, priority = self._form_values()
        ok, found = self._db_call(db.update_task, self.selected_task_id,
                                  title, description, priority)
        if ok and not found:
            self._task_missing()
        elif ok:
            self.refresh()

    def delete_task(self):
        if not self._has_selection():
            return
        title = self.title_entry.get().strip() or "this task"
        if not messagebox.askyesno("Delete task", f"Delete '{title}'?", parent=self):
            return
        ok, _ = self._db_call(db.delete_task, self.selected_task_id)
        if ok:
            self.clear_form()
            self.refresh()

    def move_task(self, status):
        if not self._has_selection():
            return
        ok, found = self._db_call(db.move_task, self.selected_task_id, status)
        if ok and not found:
            self._task_missing()
        elif ok:
            self.refresh()  # the task stays selected, now in its new column

    def clear_form(self):
        self.selected_task_id = None
        self.title_entry.delete(0, "end")
        self.description_text.delete("1.0", "end")
        self.priority_var.set(PRIORITY_NAMES[db.DEFAULT_PRIORITY])
        self.created_label.config(text="")
        for listbox in self.listboxes.values():
            listbox.selection_clear(0, "end")

    # ----------------------------------------------------------------- helpers

    def _form_values(self):
        title = self.title_entry.get()
        description = self.description_text.get("1.0", "end").strip()
        priority = PRIORITY_BY_NAME[self.priority_var.get()]
        return title, description, priority

    def _has_selection(self):
        if self.selected_task_id is None:
            messagebox.showinfo("No task selected", "Select a task first.", parent=self)
            return False
        return True

    def _task_missing(self):
        messagebox.showerror("Missing task", "This task no longer exists.", parent=self)
        self.clear_form()
        self.refresh()

    def _switch_to_default_board(self):
        ok, _ = self._db_call(db.init_db)  # re-creates the default board if needed
        if not ok:
            return
        self.board_id = db.get_board_id(self.conn)
        self.load_boards()
        self.clear_form()
        self.refresh()

    def _db_call(self, function, *args):
        """Run a database function and show any error in a message box.

        Returns (True, result) on success and (False, None) on error.
        """
        try:
            return True, function(self.conn, *args)
        except db.ValidationError as error:
            messagebox.showwarning("Invalid input", str(error), parent=self)
        except db.BoardNotFoundError as error:
            messagebox.showerror("Missing board", str(error), parent=self)
        except sqlite3.Error as error:
            messagebox.showerror("Database error", str(error), parent=self)
        return False, None

    def on_close(self):
        self.conn.close()
        self.destroy()
