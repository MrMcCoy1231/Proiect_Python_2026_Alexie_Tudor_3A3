# GUI Kanban Board

A simple Kanban board desktop application written in Python, using **Tkinter** for the
GUI and **SQLite** for storage.

Tasks are shown in three columns: **To Do**, **In Progress** and **Done**.
All data is saved in a local SQLite database (`kanban.db`), so tasks are kept
after the application is closed and opened again.

## Requirements

- Python 3.8 or newer (Tkinter and SQLite are part of the standard library,
  nothing else needs to be installed)

## How to run

```
python main.py
```

The database file `kanban.db` is created automatically next to `main.py`
on the first run.

## Project structure

| File          | Description                                              |
|---------------|----------------------------------------------------------|
| `main.py`     | Entry point, starts the application                      |
| `gui.py`      | Tkinter window (toolbar, columns and task form)          |
| `database.py` | SQLite schema, CRUD functions and input validation       |

## How to use

- **Add a task:** type a title (required), a description and choose a priority,
  then press **Add**. New tasks go to **To Do**.
- **Edit a task:** click it in any column, change the fields and press **Save changes**.
- **Delete a task:** click it and press **Delete** (you are asked to confirm).
- **Move a task:** click it and press **Move to To Do**, **Move to In Progress** or
  **Move to Done**, or simply **drag it with the mouse** and drop it on another column
  (a card with the task follows the mouse and the column under it is highlighted).
- **Clear** empties the form, so you can add a new task.
- **Search:** type in the search box to show only the tasks whose title or
  description contains that text.
- **Sort by:** order the tasks by creation date (oldest first) or by priority
  (High first). Each task shows its priority as `[H]`, `[M]` or `[L]`.
- **Boards:** choose a board from the list or create one with **New board**.
  Every board has its own tasks. The default board is called *Main*.
  **Delete board** removes the current board and all its tasks (you are asked to
  confirm; the last remaining board cannot be deleted).

## Database

| Table    | Columns                                                                    |
|----------|----------------------------------------------------------------------------|
| `boards` | `id`, `name` (unique)                                                      |
| `tasks`  | `id`, `board_id`, `title`, `description`, `status`, `priority`, `created_at` |

`status` is one of `todo`, `in_progress`, `done`; `priority` is 1 (Low), 2 (Medium) or 3 (High).

## Features

- [x] SQLite database with `boards` and `tasks` tables
- [x] CRUD functions for tasks, with validation (the title cannot be empty)
- [x] Window with three columns: To Do / In Progress / Done
- [x] Add a task with a title and a description (new tasks go to To Do)
- [x] Tasks persist between application restarts
- [x] Edit and delete tasks
- [x] Move tasks between columns (buttons or drag and drop)
- [x] Filter tasks by title or description
- [x] Sort tasks by creation date or priority
- [x] Multiple boards (create and delete)
- [x] Clear error messages for database errors, invalid input and missing boards
