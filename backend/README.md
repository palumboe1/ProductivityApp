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

## Usage examples

Every response below is real output from a running server, not an illustration.

### Create a task

```bash
curl -X POST http://127.0.0.1:8000/api/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title":"Ship the landing page","priority":"high","dueDate":"2026-08-01","notes":"Copy review first"}'
```

```jsonc
// 201 Created
{
  "title": "Ship the landing page",
  "priority": "high",
  "dueDate": "2026-08-01",
  "notes": "Copy review first",
  "id": "45e068ca-e63a-4f1e-aae0-375a26ee1105",
  "done": false,
  "createdAt": "2026-07-17T00:36:32.877922Z"
}
```

Only `title` is required. `priority` defaults to `medium`, `dueDate` to `null`, `notes` to `""`.

### List tasks

```bash
curl http://127.0.0.1:8000/api/tasks              # all
curl 'http://127.0.0.1:8000/api/tasks?status=active'
curl 'http://127.0.0.1:8000/api/tasks?status=done'
```

```jsonc
// 200 OK — already sorted: unfinished first, then priority, then soonest due
[
  { "title": "Ship the landing page", "priority": "high", "dueDate": "2026-08-01", "notes": "Copy review first", "id": "45e068ca-…", "done": false, "createdAt": "2026-07-17T00:36:32.877922Z" },
  { "title": "Write the weekly summary", "priority": "medium", "dueDate": null, "notes": "", "id": "623c9574-…", "done": false, "createdAt": "2026-07-17T00:36:32.954645Z" }
]
```

### Update a task

Partial — send only what changes. Everything else keeps its value.

```bash
curl -X PATCH http://127.0.0.1:8000/api/tasks/45e068ca-e63a-4f1e-aae0-375a26ee1105 \
  -H 'Content-Type: application/json' \
  -d '{"done":true}'
```

```jsonc
// 200 OK — title, priority, notes, createdAt all preserved
{ "id": "45e068ca-…", "title": "Ship the landing page", "done": true }
```

Send `{"dueDate": null}` to clear a due date.

### Delete

```bash
curl -X DELETE http://127.0.0.1:8000/api/tasks/45e068ca-…   # 204, empty body
curl -X DELETE http://127.0.0.1:8000/api/tasks/done          # bulk-delete completed
```

```jsonc
// 200 OK — from /api/tasks/done
{ "deleted": 1 }
```

> **Careful:** `DELETE /api/tasks/done` removes every completed task at once and there is no undo. Point `FOCUS_DB_PATH` at a scratch file if you're experimenting.

### Focus sessions

```bash
curl -X POST http://127.0.0.1:8000/api/focus-sessions   # record one
curl http://127.0.0.1:8000/api/focus-sessions           # read the count
```

```jsonc
// {"count": 1}
```

### Validation failures

```bash
curl -X POST http://127.0.0.1:8000/api/tasks \
  -H 'Content-Type: application/json' -d '{"title":"short"}'
```

```jsonc
// 422 Unprocessable Content
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": ["body", "title"],
      "msg": "String should have at least 10 characters",
      "input": "short",
      "ctx": { "min_length": 10 }
    }
  ]
}
```

`loc` ends with the offending field name — that's what `src/lib/api.js` reads to attach the message to the right input.

A missing id returns a plain `404`:

```jsonc
{ "detail": "No task with id 'does-not-exist'" }
```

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
