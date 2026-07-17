"""JSON-file storage.

One file holds everything:

    {"tasks": [ {...}, ... ], "focusSessions": 0}

Design notes:

* **Atomic writes.** Every save writes a temp file in the same directory and
  then `os.replace`s it over the real one. `os.replace` is atomic on POSIX and
  Windows, so a crash mid-write leaves the previous file intact rather than a
  half-written one.
* **Read on every call.** The file is small and this is a dev tool, so the store
  re-reads rather than caching. That means you can edit the JSON by hand and the
  API picks it up immediately, with no stale-cache class of bug.
* **A corrupt file is moved aside, not deleted**, so hand-editing mistakes are
  recoverable.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any
from uuid import uuid4

from .logging_utils import C, log_result
from .repository import (
    FocusSessionRepository,
    TaskRepository,
    sort_tasks,
)
from .schemas import Task, TaskCreate, TaskStatus, TaskUpdate

EMPTY: dict[str, Any] = {"tasks": [], "focusSessions": 0}


class JsonStore:
    """Owns the file. Both repositories share one instance."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        # Reentrant so a repository can read inside its own write lock.
        self._lock = RLock()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self.write(EMPTY)

    @property
    def path(self) -> Path:
        return self._path

    @property
    def lock(self) -> RLock:
        """Hold this across a read-modify-write so two requests can't interleave."""
        return self._lock

    def read(self) -> dict[str, Any]:
        with self._lock:
            try:
                raw = json.loads(self._path.read_text(encoding="utf-8"))
            except FileNotFoundError:
                return json.loads(json.dumps(EMPTY))
            except json.JSONDecodeError as exc:
                self._quarantine(exc)
                self.write(EMPTY)
                return json.loads(json.dumps(EMPTY))

            if not isinstance(raw, dict):
                self._quarantine(ValueError("top level is not an object"))
                self.write(EMPTY)
                return json.loads(json.dumps(EMPTY))

            raw.setdefault("tasks", [])
            raw.setdefault("focusSessions", 0)
            return raw

    def write(self, data: dict[str, Any]) -> None:
        with self._lock:
            tmp = self._path.with_name(f".{self._path.name}.{uuid4().hex}.tmp")
            try:
                # Same directory as the target, so os.replace stays on one
                # filesystem and is therefore atomic.
                tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
                os.replace(tmp, self._path)
            finally:
                tmp.unlink(missing_ok=True)

    def _quarantine(self, reason: Exception) -> None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        backup = self._path.with_name(f"{self._path.name}.corrupt-{stamp}")
        try:
            os.replace(self._path, backup)
        except OSError:
            return
        log_result(
            f"{C.RED}storage file was unreadable{C.RESET}{C.DIM} ({reason}); "
            f"moved to {backup.name} and started fresh"
        )


class JsonTaskRepository(TaskRepository):
    def __init__(self, store: JsonStore) -> None:
        self._store = store

    def _load(self) -> list[Task]:
        data = self._store.read()
        tasks: list[Task] = []
        for item in data["tasks"]:
            try:
                tasks.append(Task.model_validate(item))
            except Exception as exc:  # a hand-edited row shouldn't 500 the list
                log_result(f"{C.YELLOW}skipping unreadable task row{C.RESET}{C.DIM} ({exc})")
        return tasks

    def _save(self, tasks: list[Task]) -> None:
        data = self._store.read()
        data["tasks"] = [t.model_dump(mode="json", by_alias=True) for t in tasks]
        self._store.write(data)

    def list(self, status: TaskStatus = TaskStatus.all) -> list[Task]:
        tasks = self._load()
        if status is TaskStatus.active:
            tasks = [t for t in tasks if not t.done]
        elif status is TaskStatus.done:
            tasks = [t for t in tasks if t.done]
        return sort_tasks(tasks)

    def get(self, task_id: str) -> Task | None:
        return next((t for t in self._load() if t.id == task_id), None)

    def create(self, payload: TaskCreate) -> Task:
        task = Task(
            id=str(uuid4()),
            created_at=datetime.now(timezone.utc),
            done=False,
            **payload.model_dump(),
        )
        with self._store.lock:
            self._save([*self._load(), task])
        return task

    def update(self, task_id: str, payload: TaskUpdate) -> Task | None:
        with self._store.lock:
            tasks = self._load()
            for index, existing in enumerate(tasks):
                if existing.id != task_id:
                    continue
                # exclude_unset: an omitted field keeps its value, while an
                # explicit null (clearing a due date) still applies.
                updated = existing.model_copy(update=payload.model_dump(exclude_unset=True))
                tasks[index] = updated
                self._save(tasks)
                return updated
            return None

    def delete(self, task_id: str) -> bool:
        with self._store.lock:
            tasks = self._load()
            remaining = [t for t in tasks if t.id != task_id]
            if len(remaining) == len(tasks):
                return False
            self._save(remaining)
            return True

    def clear_done(self) -> int:
        with self._store.lock:
            tasks = self._load()
            remaining = [t for t in tasks if not t.done]
            self._save(remaining)
            return len(tasks) - len(remaining)


class JsonFocusSessionRepository(FocusSessionRepository):
    def __init__(self, store: JsonStore) -> None:
        self._store = store

    def get(self) -> int:
        return int(self._store.read().get("focusSessions", 0))

    def increment(self) -> int:
        with self._store.lock:
            data = self._store.read()
            data["focusSessions"] = int(data.get("focusSessions", 0)) + 1
            self._store.write(data)
            return data["focusSessions"]
