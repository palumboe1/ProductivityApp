"""Storage contracts and in-memory implementations.

`TaskRepository` and `FocusSessionRepository` are the contracts the routes
depend on — the routers never touch storage directly.

Implementations:
  * this module — in-memory dicts, wiped on restart. Used by the test suite,
    which wants speed and isolation over durability.
  * `json_store.py` — persists to a local JSON file. This is what the running
    app uses (wired in `deps.py`).

Adding a real database later means writing a third implementation of these same
interfaces and changing one line in `deps.py`.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import date, datetime, timezone
from threading import RLock

from .schemas import Priority, Task, TaskCreate, TaskStatus, TaskUpdate

_PRIORITY_ORDER = {Priority.high: 0, Priority.medium: 1, Priority.low: 2}


def _sort_key(task: Task):
    return (
        task.done,
        _PRIORITY_ORDER[task.priority],
        task.due_date or date.max,
        task.created_at,
    )


def sort_tasks(tasks: list[Task]) -> list[Task]:
    """Unfinished first, then priority, then soonest due date.

    Mirrors the ordering the React app used, so the list looks the same.
    Tasks with no due date sort last rather than jumping to the top.
    Shared by every implementation so ordering can't drift between them.
    """
    return sorted(tasks, key=_sort_key)


class TaskRepository(ABC):
    @abstractmethod
    def list(self, status: TaskStatus = TaskStatus.all) -> list[Task]: ...

    @abstractmethod
    def get(self, task_id: str) -> Task | None: ...

    @abstractmethod
    def create(self, payload: TaskCreate) -> Task: ...

    @abstractmethod
    def update(self, task_id: str, payload: TaskUpdate) -> Task | None: ...

    @abstractmethod
    def delete(self, task_id: str) -> bool: ...

    @abstractmethod
    def clear_done(self) -> int: ...


class InMemoryTaskRepository(TaskRepository):
    """Dict-backed stand-in for a real database.

    Guarded by a lock because uvicorn may run handlers on a thread pool, and a
    read-modify-write on a plain dict is not atomic across threads.
    """

    def __init__(self, seed: list[Task] | None = None) -> None:
        self._tasks: dict[str, Task] = {t.id: t for t in (seed or [])}
        self._lock = RLock()

    def list(self, status: TaskStatus = TaskStatus.all) -> list[Task]:
        with self._lock:
            tasks = list(self._tasks.values())
        if status is TaskStatus.active:
            tasks = [t for t in tasks if not t.done]
        elif status is TaskStatus.done:
            tasks = [t for t in tasks if t.done]
        return sort_tasks(tasks)

    def get(self, task_id: str) -> Task | None:
        with self._lock:
            return self._tasks.get(task_id)

    def create(self, payload: TaskCreate) -> Task:
        task = Task(
            id=str(uuid.uuid4()),
            created_at=datetime.now(timezone.utc),
            done=False,
            **payload.model_dump(),
        )
        with self._lock:
            self._tasks[task.id] = task
        return task

    def update(self, task_id: str, payload: TaskUpdate) -> Task | None:
        with self._lock:
            existing = self._tasks.get(task_id)
            if existing is None:
                return None
            # exclude_unset so an omitted field keeps its value, while an
            # explicit null (e.g. clearing a due date) still applies.
            changes = payload.model_dump(exclude_unset=True)
            updated = existing.model_copy(update=changes)
            self._tasks[task_id] = updated
            return updated

    def delete(self, task_id: str) -> bool:
        with self._lock:
            return self._tasks.pop(task_id, None) is not None

    def clear_done(self) -> int:
        with self._lock:
            done_ids = [tid for tid, t in self._tasks.items() if t.done]
            for tid in done_ids:
                del self._tasks[tid]
            return len(done_ids)


class FocusSessionRepository(ABC):
    """Counter for completed Pomodoro focus blocks."""

    @abstractmethod
    def get(self) -> int: ...

    @abstractmethod
    def increment(self) -> int: ...


class InMemoryFocusSessionRepository(FocusSessionRepository):
    def __init__(self, count: int = 0) -> None:
        self._count = count
        self._lock = RLock()

    def get(self) -> int:
        with self._lock:
            return self._count

    def increment(self) -> int:
        with self._lock:
            self._count += 1
            return self._count
