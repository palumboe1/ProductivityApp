from typing import Annotated

from fastapi import APIRouter, Depends, status

from ..deps import get_session_repo
from ..repository import FocusSessionRepository
from ..schemas import FocusSessions

router = APIRouter(prefix="/api/focus-sessions", tags=["focus-sessions"])

Repo = Annotated[FocusSessionRepository, Depends(get_session_repo)]


@router.get("", response_model=FocusSessions)
def get_sessions(repo: Repo) -> FocusSessions:
    return FocusSessions(count=repo.get())


@router.post("", response_model=FocusSessions, status_code=status.HTTP_201_CREATED)
def record_session(repo: Repo) -> FocusSessions:
    """Record one completed focus block."""
    return FocusSessions(count=repo.increment())
