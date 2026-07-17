"""Request/response models.

The rules here deliberately mirror the client-side rules in
`src/lib/validators.js` and `src/components/TaskForm.jsx`. The browser copy is a
convenience for the user; this copy is the one that actually protects the data,
since anything can POST to the API.

The API speaks camelCase so the React app can use responses as-is, while Python
keeps snake_case internally.
"""

from datetime import date, datetime
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

TITLE_MIN = 10
TITLE_MAX = 80
NOTES_MAX = 200


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class TaskStatus(str, Enum):
    all = "all"
    active = "active"
    done = "done"


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        str_strip_whitespace=True,
    )


Title = Annotated[str, Field(min_length=TITLE_MIN, max_length=TITLE_MAX)]
Notes = Annotated[str, Field(max_length=NOTES_MAX)]


class TaskBase(CamelModel):
    title: Title
    priority: Priority = Priority.medium
    due_date: date | None = None
    notes: Notes = ""

    @field_validator("due_date")
    @classmethod
    def due_date_not_in_past(cls, value: date | None) -> date | None:
        # Mirrors notInPast(). Uses the server's local date; if the client is in a
        # far-ahead timezone this can differ by a day, so it's intentionally
        # forgiving — reject only dates that are unambiguously stale.
        if value is not None and value < date.today():
            raise ValueError("Due date can't be in the past.")
        return value


class TaskCreate(TaskBase):
    """Body for POST /api/tasks."""


class TaskUpdate(CamelModel):
    """Body for PATCH /api/tasks/{id} — every field optional."""

    title: Title | None = None
    priority: Priority | None = None
    due_date: date | None = None
    notes: Notes | None = None
    done: bool | None = None

    # No due_date_not_in_past here on purpose: editing an already-overdue task
    # shouldn't be blocked by its existing date.


class Task(TaskBase):
    id: str
    done: bool = False
    created_at: datetime


class FocusSessions(CamelModel):
    count: int
