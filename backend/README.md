# Focus API

FastAPI backend for the Focus app. Storage is a local JSON file — no database server to install.

## Run it

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Interactive docs: <http://127.0.0.1:8000/docs>

The frontend expects the API on port 8000; Vite proxies `/api` there (see `vite.config.js`), so the browser only ever talks to port 5173.

## Endpoints

| Method   | Path                  | Purpose                                     |
| -------- | --------------------- | ------------------------------------------- |
| `GET`    | `/api/tasks`          | List tasks. `?status=all\|active\|done`     |
| `POST`   | `/api/tasks`          | Create a task                               |
| `GET`    | `/api/tasks/{id}`     | Fetch one task                              |
| `PATCH`  | `/api/tasks/{id}`     | Partial update — send only changed fields   |
| `DELETE` | `/api/tasks/{id}`     | Delete a task                               |
| `DELETE` | `/api/tasks/done`     | Bulk-delete completed tasks                 |
| `GET`    | `/api/focus-sessions` | Completed Pomodoro count                    |
| `POST`   | `/api/focus-sessions` | Record one completed focus block            |
| `GET`    | `/api/health`         | Liveness + which file storage is using      |

The API speaks camelCase (`dueDate`, `createdAt`) so the React client can use responses as-is. Python keeps snake_case internally.

## Validation

Rules live in `schemas.py` and mirror the browser-side rules in `src/lib/validators.js`. The browser copy is a convenience; **this copy is the one that protects the data**, since anything can POST to the API.

- `title` — required, 10–80 characters, trimmed
- `notes` — 200 characters max
- `dueDate` — a real date, not in the past (on create; edits may set a past date)
- `priority` — one of `low` / `medium` / `high`

A bad body returns `422` with per-field detail, which the frontend maps back onto the offending input.

## Storage

`data/db.json`, created on first run:

```json
{ "tasks": [], "focusSessions": 0 }
```

It's gitignored — it's your local data, not source. Point somewhere else with `FOCUS_DB_PATH=/tmp/focus.json`.

Notes on the implementation (`json_store.py`):

- **Writes are atomic.** Each save writes a temp file and `os.replace`s it over the target, so a crash mid-write can't leave a half-written file.
- **Reads hit the file every time.** No cache, so you can hand-edit the JSON and the API picks it up on the next request.
- **A corrupt file is moved aside, not deleted** (`db.json.corrupt-<timestamp>`), and the app starts fresh rather than refusing to boot.

### Swapping in a real database

`repository.py` defines `TaskRepository` / `FocusSessionRepository` as abstract interfaces. Routers depend on those, never on a concrete class. To move to Postgres or SQLite: write a third implementation of the same interface and change the three lines in `deps.py`. Nothing else needs to move.

## Request logging

Every request prints as it happens, so you can watch traffic live:

```
20:32:59.006  → POST   /api/tasks
20:32:59.008    create_task  title='Ship the landing page' priority='high'
20:32:59.009      ↳ created f921eb0b-5b05-4898-9760-720377d27fc0
20:32:59.010  ← 201    POST /api/tasks (3.2ms)
```

Rejected requests print the reason, not just the status code. Set `NO_COLOR=1` to drop the ANSI colour.

## Tests

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest tests -q
```

`test_tasks.py` covers the HTTP layer against in-memory storage (fast, isolated — each test gets its own repository via `dependency_overrides`). `test_json_store.py` covers the real file layer in a tmp dir: persistence across restarts, atomic writes, and corruption recovery.
