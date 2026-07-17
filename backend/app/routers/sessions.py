from typing import Annotated

from fastapi import APIRouter, Depends, status

from ..deps import get_session_repo
from ..logging_utils import log_call, log_result
from ..repository import FocusSessionRepository
from ..schemas import FocusSessions

router = APIRouter(prefix="/api/focus-sessions", tags=["focus-sessions"])

Repo = Annotated[FocusSessionRepository, Depends(get_session_repo)]


@router.get("", response_model=FocusSessions)
def get_sessions(repo: Repo) -> FocusSessions:
    log_call("get_sessions")
    count = repo.get()
    log_result(f"count is {count}")
    return FocusSessions(count=count)


@router.post("", response_model=FocusSessions, status_code=status.HTTP_201_CREATED)
def record_session(repo: Repo) -> FocusSessions:
    """Record one completed focus block."""
    log_call("record_session")
    count = repo.increment()
    log_result(f"focus session logged — count is now {count}")
    return FocusSessions(count=count)
