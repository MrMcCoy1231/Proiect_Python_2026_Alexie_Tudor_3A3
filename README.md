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
| `gui.py`      | Tkinter window (columns and task form)                   |
| `database.py` | SQLite schema, CRUD functions and input validation       |

## Features

- [x] SQLite database with `boards` and `tasks` tables
- [x] CRUD functions for tasks, with validation (the title cannot be empty)
- [x] Window with three columns: To Do / In Progress / Done
- [x] Add a task with a title and a description (new tasks go to To Do)
- [x] Tasks persist between application restarts
- [ ] Edit and delete tasks
- [ ] Move tasks between columns
- [ ] Filter tasks by title or description
- [ ] Sort tasks by creation date or priority
- [ ] Clear error messages for database errors, invalid input and missing boards
