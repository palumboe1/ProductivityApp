from datetime import date, timedelta

TOMORROW = (date.today() + timedelta(days=1)).isoformat()
YESTERDAY = (date.today() - timedelta(days=1)).isoformat()


class TestCreate:
    def test_creates_with_defaults(self, client):
        response = client.post("/api/tasks", json={"title": "Write the report now"})
        assert response.status_code == 201
        body = response.json()
        assert body["title"] == "Write the report now"
        assert body["priority"] == "medium"
        assert body["done"] is False
        assert body["dueDate"] is None
        assert body["notes"] == ""
        assert body["id"] and body["createdAt"]

    def test_accepts_all_fields(self, client):
        response = client.post(
            "/api/tasks",
            json={
                "title": "Ship the landing page",
                "priority": "high",
                "dueDate": TOMORROW,
                "notes": "Copy review first",
            },
        )
        assert response.status_code == 201
        assert response.json()["dueDate"] == TOMORROW

    def test_ids_are_unique(self, make_task):
        assert make_task()["id"] != make_task()["id"]

    def test_trims_whitespace(self, client):
        response = client.post("/api/tasks", json={"title": "   Padded title here   "})
        assert response.json()["title"] == "Padded title here"


class TestCreateValidation:
    def test_rejects_missing_title(self, client):
        assert client.post("/api/tasks", json={}).status_code == 422

    def test_rejects_short_title(self, client):
        response = client.post("/api/tasks", json={"title": "too short"})
        assert response.status_code == 422
        assert "at least 10" in response.text

    def test_rejects_whitespace_only_title(self, client):
        # Stripping happens before length validation, so this is a length error.
        assert client.post("/api/tasks", json={"title": "        "}).status_code == 422

    def test_rejects_long_title(self, client):
        assert client.post("/api/tasks", json={"title": "x" * 81}).status_code == 422

    def test_rejects_long_notes(self, client):
        response = client.post(
            "/api/tasks", json={"title": "A perfectly fine title", "notes": "y" * 201}
        )
        assert response.status_code == 422

    def test_rejects_past_due_date(self, client):
        response = client.post(
            "/api/tasks", json={"title": "A perfectly fine title", "dueDate": YESTERDAY}
        )
        assert response.status_code == 422
        assert "past" in response.text

    def test_accepts_today_as_due_date(self, client):
        response = client.post(
            "/api/tasks",
            json={"title": "A perfectly fine title", "dueDate": date.today().isoformat()},
        )
        assert response.status_code == 201

    def test_rejects_unknown_priority(self, client):
        response = client.post(
            "/api/tasks", json={"title": "A perfectly fine title", "priority": "urgent"}
        )
        assert response.status_code == 422

    def test_rejects_malformed_date(self, client):
        response = client.post(
            "/api/tasks", json={"title": "A perfectly fine title", "dueDate": "not-a-date"}
        )
        assert response.status_code == 422


class TestRead:
    def test_lists_empty(self, client):
        assert client.get("/api/tasks").json() == []

    def test_gets_one(self, client, make_task):
        task = make_task()
        assert client.get(f"/api/tasks/{task['id']}").json() == task

    def test_get_missing_is_404(self, client):
        assert client.get("/api/tasks/nope").status_code == 404

    def test_sorts_unfinished_then_priority(self, client, make_task):
        low = make_task(title="Low priority item", priority="low")
        high = make_task(title="High priority item", priority="high")
        done = make_task(title="Already finished item", priority="high")
        client.patch(f"/api/tasks/{done['id']}", json={"done": True})

        titles = [t["title"] for t in client.get("/api/tasks").json()]
        assert titles == [high["title"], low["title"], done["title"]]

    def test_sorts_by_due_date_within_priority(self, client, make_task):
        later = (date.today() + timedelta(days=9)).isoformat()
        make_task(title="Due much later on", dueDate=later)
        make_task(title="Due tomorrow already", dueDate=TOMORROW)
        make_task(title="No due date at all")

        titles = [t["title"] for t in client.get("/api/tasks").json()]
        assert titles == ["Due tomorrow already", "Due much later on", "No due date at all"]

    def test_filters_by_status(self, client, make_task):
        active = make_task(title="Still to be done")
        done = make_task(title="This one is finished")
        client.patch(f"/api/tasks/{done['id']}", json={"done": True})

        assert [t["title"] for t in client.get("/api/tasks?status=active").json()] == [
            active["title"]
        ]
        assert [t["title"] for t in client.get("/api/tasks?status=done").json()] == [
            done["title"]
        ]
        assert len(client.get("/api/tasks?status=all").json()) == 2

    def test_rejects_bad_status_filter(self, client):
        assert client.get("/api/tasks?status=bogus").status_code == 422


class TestUpdate:
    def test_toggles_done(self, client, make_task):
        task = make_task()
        response = client.patch(f"/api/tasks/{task['id']}", json={"done": True})
        assert response.status_code == 200
        assert response.json()["done"] is True

    def test_partial_update_leaves_other_fields(self, client, make_task):
        task = make_task(notes="Keep me", priority="high")
        updated = client.patch(
            f"/api/tasks/{task['id']}", json={"title": "A brand new title"}
        ).json()
        assert updated["title"] == "A brand new title"
        assert updated["notes"] == "Keep me"
        assert updated["priority"] == "high"
        assert updated["id"] == task["id"]
        assert updated["createdAt"] == task["createdAt"]

    def test_can_clear_due_date(self, client, make_task):
        task = make_task(dueDate=TOMORROW)
        assert client.patch(f"/api/tasks/{task['id']}", json={"dueDate": None}).json()[
            "dueDate"
        ] is None

    def test_allows_past_due_date_on_edit(self, client, make_task):
        """Editing an already-overdue task must not be blocked by its old date."""
        task = make_task()
        response = client.patch(f"/api/tasks/{task['id']}", json={"dueDate": YESTERDAY})
        assert response.status_code == 200

    def test_still_validates_title_on_update(self, client, make_task):
        task = make_task()
        assert client.patch(f"/api/tasks/{task['id']}", json={"title": "eh"}).status_code == 422

    def test_update_missing_is_404(self, client):
        assert client.patch("/api/tasks/nope", json={"done": True}).status_code == 404


class TestDelete:
    def test_deletes(self, client, make_task):
        task = make_task()
        assert client.delete(f"/api/tasks/{task['id']}").status_code == 204
        assert client.get(f"/api/tasks/{task['id']}").status_code == 404

    def test_delete_missing_is_404(self, client):
        assert client.delete("/api/tasks/nope").status_code == 404

    def test_delete_is_not_idempotent_after_first(self, client, make_task):
        task = make_task()
        client.delete(f"/api/tasks/{task['id']}")
        assert client.delete(f"/api/tasks/{task['id']}").status_code == 404

    def test_clear_done_removes_only_completed(self, client, make_task):
        keep = make_task(title="Still to be done")
        done = make_task(title="This one is finished")
        client.patch(f"/api/tasks/{done['id']}", json={"done": True})

        response = client.delete("/api/tasks/done")
        assert response.status_code == 200
        assert response.json() == {"deleted": 1}
        assert [t["title"] for t in client.get("/api/tasks").json()] == [keep["title"]]

    def test_clear_done_with_none_done(self, client, make_task):
        make_task()
        assert client.delete("/api/tasks/done").json() == {"deleted": 0}


class TestFocusSessions:
    def test_starts_at_zero(self, client):
        assert client.get("/api/focus-sessions").json() == {"count": 0}

    def test_increments(self, client):
        assert client.post("/api/focus-sessions").json() == {"count": 1}
        assert client.post("/api/focus-sessions").json() == {"count": 2}
        assert client.get("/api/focus-sessions").json() == {"count": 2}


class TestIsolation:
    """Guards the fixture itself: state must not leak between tests."""

    def test_a_creates(self, make_task):
        make_task()

    def test_b_sees_empty(self, client):
        assert client.get("/api/tasks").json() == []


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"
