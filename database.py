"""SQLite data layer for the Kanban board.

All functions receive an open connection, so the logic stays independent
of the GUI and is easy to test.
"""

import os
import sqlite3
from datetime import datetime

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kanban.db")

STATUSES = ("todo", "in_progress", "done")
PRIORITIES = (1, 2, 3)  # 1 = Low, 2 = Medium, 3 = High
DEFAULT_PRIORITY = 2
DEFAULT_BOARD = "Main"

# How get_tasks() can order the tasks.
SORT_ORDERS = {
    "date": "created_at, id",                       # oldest first
    "priority": "priority DESC, created_at, id",    # High -> Low
}


class ValidationError(Exception):
    """Raised when the user gives invalid input (e.g. an empty title)."""


class BoardNotFoundError(LookupError):
    """Raised when a board id does not exist in the database."""


def connect(db_file=DB_FILE):
    """Open a connection to the database file."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row  # rows can be read like dicts: row["title"]
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn):
    """Create the tables (if missing) and the default board (if there is no board)."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS boards (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            board_id    INTEGER NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
            title       TEXT NOT NULL CHECK (length(trim(title)) > 0),
            description TEXT NOT NULL DEFAULT '',
            status      TEXT NOT NULL DEFAULT 'todo'
                        CHECK (status IN ('todo', 'in_progress', 'done')),
            priority    INTEGER NOT NULL DEFAULT 2 CHECK (priority IN (1, 2, 3)),
            created_at  TEXT NOT NULL
        );
        """
    )
    if conn.execute("SELECT COUNT(*) FROM boards").fetchone()[0] == 0:
        conn.execute("INSERT INTO boards (name) VALUES (?)", (DEFAULT_BOARD,))
    conn.commit()


# ---------------------------------------------------------------- validation

def _clean_title(title):
    title = (title or "").strip()
    if not title:
        raise ValidationError("The task title cannot be empty.")
    return title


def _check_status(status):
    if status not in STATUSES:
        raise ValidationError(f"Unknown status: {status!r}.")


def _check_priority(priority):
    if priority not in PRIORITIES:
        raise ValidationError(f"Priority must be one of {PRIORITIES}.")


# -------------------------------------------------------------------- boards

def get_board_id(conn, name=DEFAULT_BOARD):
    """Return the id of the board with this name, or None if it does not exist."""
    row = conn.execute("SELECT id FROM boards WHERE name = ?", (name,)).fetchone()
    return row["id"] if row else None


def get_boards(conn):
    """Return all boards, in the order they were created."""
    return conn.execute("SELECT * FROM boards ORDER BY id").fetchall()


def create_board(conn, name):
    """Create a new board and return its id."""
    name = (name or "").strip()
    if not name:
        raise ValidationError("The board name cannot be empty.")
    try:
        cursor = conn.execute("INSERT INTO boards (name) VALUES (?)", (name,))
    except sqlite3.IntegrityError:
        raise ValidationError(f"A board named '{name}' already exists.") from None
    conn.commit()
    return cursor.lastrowid


def delete_board(conn, board_id):
    """Delete a board together with all its tasks.

    The last remaining board cannot be deleted (the app always needs one).
    """
    _check_board(conn, board_id)
    board_count = conn.execute("SELECT COUNT(*) FROM boards").fetchone()[0]
    if board_count <= 1:
        raise ValidationError("You cannot delete the only board.")
    conn.execute("DELETE FROM tasks WHERE board_id = ?", (board_id,))
    conn.execute("DELETE FROM boards WHERE id = ?", (board_id,))
    conn.commit()


def _check_board(conn, board_id):
    row = conn.execute("SELECT id FROM boards WHERE id = ?", (board_id,)).fetchone()
    if row is None:
        raise BoardNotFoundError(f"The board with id {board_id} does not exist.")


# --------------------------------------------------------------------- tasks

def create_task(conn, board_id, title, description="", priority=DEFAULT_PRIORITY):
    """Insert a new task in the 'todo' column and return its id."""
    title = _clean_title(title)
    _check_priority(priority)
    _check_board(conn, board_id)
    cursor = conn.execute(
        "INSERT INTO tasks (board_id, title, description, status, priority, created_at) "
        "VALUES (?, ?, ?, 'todo', ?, ?)",
        (board_id, title, (description or "").strip(), priority,
         datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    return cursor.lastrowid


def get_task(conn, task_id):
    """Return one task (a Row) or None if it does not exist."""
    return conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()


def get_tasks(conn, board_id, search="", sort_by="date"):
    """Return the tasks of a board.

    search  -- keep only tasks whose title or description contains this text
               (case-insensitive); empty means all tasks
    sort_by -- "date" (oldest first) or "priority" (High first)
    """
    if sort_by not in SORT_ORDERS:
        raise ValidationError(f"Unknown sort option: {sort_by!r}.")
    _check_board(conn, board_id)

    # Escape the LIKE wildcards so that "%" or "_" typed by the user are searched literally.
    text = (search or "").strip()
    text = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{text}%"

    return conn.execute(
        "SELECT * FROM tasks "
        "WHERE board_id = ? "
        "AND (title LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\') "
        f"ORDER BY {SORT_ORDERS[sort_by]}",
        (board_id, pattern, pattern),
    ).fetchall()


def update_task(conn, task_id, title, description="", priority=DEFAULT_PRIORITY):
    """Change the title, description and priority of a task.

    Returns True if the task existed, False otherwise.
    """
    title = _clean_title(title)
    _check_priority(priority)
    cursor = conn.execute(
        "UPDATE tasks SET title = ?, description = ?, priority = ? WHERE id = ?",
        (title, (description or "").strip(), priority, task_id),
    )
    conn.commit()
    return cursor.rowcount > 0


def move_task(conn, task_id, status):
    """Move a task to another column. Returns True if the task existed."""
    _check_status(status)
    cursor = conn.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
    conn.commit()
    return cursor.rowcount > 0


def delete_task(conn, task_id):
    """Delete a task. Returns True if the task existed."""
    cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    return cursor.rowcount > 0
