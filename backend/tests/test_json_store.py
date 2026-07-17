"""Tests for the JSON-file storage layer.

These exercise the real file implementation (in a tmp_path), unlike the router
tests which run against in-memory storage.
"""

import json
from datetime import date, timedelta

import pytest

from app.json_store import JsonFocusSessionRepository, JsonStore, JsonTaskRepository
from app.schemas import Priority, TaskCreate, TaskStatus, TaskUpdate

TOMORROW = date.today() + timedelta(days=1)


@pytest.fixture
def store(tmp_path):
    return JsonStore(tmp_path / "db.json")


@pytest.fixture
def repo(store):
    return JsonTaskRepository(store)


def make(title="Write the quarterly report", **kw):
    return TaskCreate(title=title, **kw)


class TestFileLifecycle:
    def test_creates_file_and_parent_dir(self, tmp_path):
        path = tmp_path / "nested" / "deeper" / "db.json"
        JsonStore(path)
        assert path.exists()
        assert json.loads(path.read_text()) == {"tasks": [], "focusSessions": 0}

    def test_does_not_clobber_existing_file(self, tmp_path):
        path = tmp_path / "db.json"
        path.write_text(json.dumps({"tasks": [], "focusSessions": 7}))
        assert JsonStore(path).read()["focusSessions"] == 7

    def test_writes_readable_json(self, repo, store):
        repo.create(make())
        raw = json.loads(store.path.read_text())
        assert len(raw["tasks"]) == 1
        assert raw["tasks"][0]["title"] == "Write the quarterly report"
        # camelCase on disk, matching the API and the React client.
        assert "dueDate" in raw["tasks"][0]
        assert "createdAt" in raw["tasks"][0]

    def test_leaves_no_temp_files_behind(self, repo, store):
        repo.create(make())
        repo.create(make(title="Another perfectly good title"))
        leftovers = [p.name for p in store.path.parent.iterdir() if p.name != store.path.name]
        assert leftovers == []


class TestPersistence:
    def test_survives_a_new_repository_instance(self, store):
        created = JsonTaskRepository(store).create(make())
        # A fresh repo + fresh store over the same path = simulated restart.
        reopened = JsonTaskRepository(JsonStore(store.path))
        assert [t.id for t in reopened.list()] == [created.id]

    def test_round_trips_every_field(self, store):
        original = JsonTaskRepository(store).create(
            make(priority=Priority.high, due_date=TOMORROW, notes="Some notes here")
        )
        loaded = JsonTaskRepository(JsonStore(store.path)).get(original.id)
        assert loaded == original

    def test_sessions_persist(self, store):
        JsonFocusSessionRepository(store).increment()
        JsonFocusSessionRepository(store).increment()
        assert JsonFocusSessionRepository(JsonStore(store.path)).get() == 2

    def test_tasks_and_sessions_share_one_file_without_clobbering(self, store):
        JsonFocusSessionRepository(store).increment()
        JsonTaskRepository(store).create(make())
        raw = json.loads(store.path.read_text())
        assert raw["focusSessions"] == 1
        assert len(raw["tasks"]) == 1


class TestCrud:
    def test_create_and_get(self, repo):
        task = repo.create(make())
        assert repo.get(task.id) == task

    def test_get_missing_returns_none(self, repo):
        assert repo.get("nope") is None

    def test_update_persists(self, repo, store):
        task = repo.create(make())
        repo.update(task.id, TaskUpdate(done=True))
        assert json.loads(store.path.read_text())["tasks"][0]["done"] is True

    def test_update_missing_returns_none(self, repo):
        assert repo.update("nope", TaskUpdate(done=True)) is None

    def test_partial_update_keeps_other_fields(self, repo):
        task = repo.create(make(notes="Keep me", priority=Priority.high))
        updated = repo.update(task.id, TaskUpdate(done=True))
        assert updated.notes == "Keep me"
        assert updated.priority is Priority.high
        assert updated.created_at == task.created_at

    def test_delete_persists(self, repo, store):
        task = repo.create(make())
        assert repo.delete(task.id) is True
        assert json.loads(store.path.read_text())["tasks"] == []

    def test_delete_missing_returns_false(self, repo):
        assert repo.delete("nope") is False

    def test_clear_done(self, repo):
        keep = repo.create(make(title="Still to be done here"))
        done = repo.create(make(title="This one is finished"))
        repo.update(done.id, TaskUpdate(done=True))
        assert repo.clear_done() == 1
        assert [t.id for t in repo.list()] == [keep.id]

    def test_filters(self, repo):
        active = repo.create(make(title="Still to be done here"))
        done = repo.create(make(title="This one is finished"))
        repo.update(done.id, TaskUpdate(done=True))
        assert [t.id for t in repo.list(TaskStatus.active)] == [active.id]
        assert [t.id for t in repo.list(TaskStatus.done)] == [done.id]
        assert len(repo.list(TaskStatus.all)) == 2

    def test_ordering_matches_the_frontend(self, repo):
        low = repo.create(make(title="Low priority item", priority=Priority.low))
        high = repo.create(make(title="High priority item", priority=Priority.high))
        done = repo.create(make(title="Finished high item", priority=Priority.high))
        repo.update(done.id, TaskUpdate(done=True))
        assert [t.id for t in repo.list()] == [high.id, low.id, done.id]


class TestResilience:
    def test_corrupt_file_is_quarantined_not_lost(self, tmp_path):
        path = tmp_path / "db.json"
        path.write_text("{ this is not valid json")
        store = JsonStore(path)

        assert store.read() == {"tasks": [], "focusSessions": 0}
        backups = list(tmp_path.glob("db.json.corrupt-*"))
        assert len(backups) == 1
        # The original bytes are recoverable, not deleted.
        assert backups[0].read_text() == "{ this is not valid json"

    def test_non_object_top_level_is_quarantined(self, tmp_path):
        path = tmp_path / "db.json"
        path.write_text("[1, 2, 3]")
        store = JsonStore(path)
        assert store.read() == {"tasks": [], "focusSessions": 0}
        assert len(list(tmp_path.glob("db.json.corrupt-*"))) == 1

    def test_missing_keys_are_defaulted(self, tmp_path):
        path = tmp_path / "db.json"
        path.write_text("{}")
        assert JsonStore(path).read() == {"tasks": [], "focusSessions": 0}

    def test_one_bad_row_does_not_break_the_list(self, store, repo):
        good = repo.create(make())
        data = store.read()
        data["tasks"].append({"id": "broken", "title": "x"})  # missing required fields
        store.write(data)

        listed = repo.list()
        assert [t.id for t in listed] == [good.id]

    def test_hand_edits_are_picked_up_without_restart(self, store, repo):
        repo.create(make())
        data = store.read()
        data["tasks"][0]["title"] = "Edited by hand in the file"
        store.write(data)
        assert repo.list()[0].title == "Edited by hand in the file"
