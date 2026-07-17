"""Dependency wiring.

The single place that decides which storage implementation the app uses.
Swapping in a real database later means changing the three lines below and
nothing else — routers depend on the interfaces, not these classes.

Tests bypass this entirely via `app.dependency_overrides` (see tests/conftest.py)
so they run against in-memory storage and never touch the JSON file.
"""

import os
from pathlib import Path

from .json_store import JsonFocusSessionRepository, JsonStore, JsonTaskRepository
from .repository import FocusSessionRepository, TaskRepository

# Override with FOCUS_DB_PATH to point at a different file.
DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "db.json"
DB_PATH = Path(os.environ.get("FOCUS_DB_PATH", DEFAULT_DB_PATH))

_store = JsonStore(DB_PATH)
_tasks = JsonTaskRepository(_store)
_sessions = JsonFocusSessionRepository(_store)


def get_store() -> JsonStore:
    return _store


def get_task_repo() -> TaskRepository:
    return _tasks


def get_session_repo() -> FocusSessionRepository:
    return _sessions
