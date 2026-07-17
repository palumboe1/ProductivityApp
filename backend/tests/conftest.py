import pytest
from fastapi.testclient import TestClient

from app.deps import get_session_repo, get_task_repo
from app.main import app
from app.repository import InMemoryFocusSessionRepository, InMemoryTaskRepository


@pytest.fixture
def client():
    """A client backed by empty in-memory repositories.

    Overriding the dependencies gives each test its own storage, so tests stay
    isolated from each other *and* never read or write the real JSON file.
    """
    tasks = InMemoryTaskRepository()
    sessions = InMemoryFocusSessionRepository()
    app.dependency_overrides[get_task_repo] = lambda: tasks
    app.dependency_overrides[get_session_repo] = lambda: sessions
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def make_task(client):
    """Create a task via the API and return the response body."""

    def _make(**overrides):
        body = {"title": "Write the quarterly report", "priority": "medium"} | overrides
        response = client.post("/api/tasks", json=body)
        assert response.status_code == 201, response.text
        return response.json()

    return _make
