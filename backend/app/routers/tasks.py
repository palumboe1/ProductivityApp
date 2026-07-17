from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from ..deps import get_task_repo
from ..logging_utils import log_call, log_result
from ..repository import TaskRepository
from ..schemas import Task, TaskCreate, TaskStatus, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

Repo = Annotated[TaskRepository, Depends(get_task_repo)]


def _get_or_404(repo: TaskRepository, task_id: str) -> Task:
    task = repo.get(task_id)
    if task is None:
        log_result(f"no task with id {task_id!r}")
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No task with id {task_id!r}")
    return task


@router.get("", response_model=list[Task])
def list_tasks(
    repo: Repo,
    status_filter: Annotated[TaskStatus, Query(alias="status")] = TaskStatus.all,
) -> list[Task]:
    """List tasks, most relevant first. Optionally filter by status."""
    log_call("list_tasks", status=status_filter.value)
    tasks = repo.list(status_filter)
    log_result(f"returned {len(tasks)} task(s)")
    return tasks


@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, repo: Repo) -> Task:
    """Create a task. Invalid bodies get a 422 with per-field detail."""
    log_call(
        "create_task",
        title=payload.title,
        priority=payload.priority.value,
        dueDate=payload.due_date,
    )
    task = repo.create(payload)
    log_result(f"created {task.id}")
    return task


@router.delete("/done", status_code=status.HTTP_200_OK)
def clear_done(repo: Repo) -> dict[str, int]:
    """Bulk-delete completed tasks.

    Declared before /{task_id} so the literal path wins the route match.
    """
    log_call("clear_done")
    deleted = repo.clear_done()
    log_result(f"deleted {deleted} completed task(s)")
    return {"deleted": deleted}


@router.get("/{task_id}", response_model=Task)
def get_task(task_id: str, repo: Repo) -> Task:
    log_call("get_task", id=task_id)
    task = _get_or_404(repo, task_id)
    log_result(f"found {task.title!r}")
    return task


@router.patch("/{task_id}", response_model=Task)
def update_task(task_id: str, payload: TaskUpdate, repo: Repo) -> Task:
    """Partial update — send only the fields that change."""
    changes = payload.model_dump(exclude_unset=True, by_alias=True)
    log_call("update_task", id=task_id, changes=changes)
    updated = repo.update(task_id, payload)
    if updated is None:
        log_result(f"no task with id {task_id!r}")
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No task with id {task_id!r}")
    log_result(f"updated {updated.title!r}")
    return updated


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: str, repo: Repo) -> Response:
    log_call("delete_task", id=task_id)
    if not repo.delete(task_id):
        log_result(f"no task with id {task_id!r}")
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No task with id {task_id!r}")
    log_result("deleted")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
