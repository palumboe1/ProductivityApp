# Focus

A productivity app: a task list with priorities and due dates, plus a Pomodoro timer. React frontend, FastAPI backend, JSON file for storage.

## Prerequisites

| Need       | Version                        | Check with       |
| ---------- | ------------------------------ | ---------------- |
| Node.js    | `^20.19` or `>=22.12` (Vite 8) | `node -v`        |
| Python     | 3.10 or newer (FastAPI)        | `python3 -V`     |

Developed against Node 24.2 and Python 3.14.

> **Check what `python3` actually points at** before creating the venv:
>
> ```bash
> which python3
> ```
>
> If it resolves inside another project's virtualenv (a `pipenv`/`virtualenvs` path rather than `/opt/homebrew/bin` or `/usr/bin`), that environment is active and the venv below will be built from the wrong interpreter. Run `deactivate`, or use an explicit interpreter: `/opt/homebrew/bin/python3 -m venv .venv`.

## Getting started

You need **two terminals** — the frontend and the API run as separate servers.

**Terminal 1 — API** (port 8000):

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — website** (port 8000 must already be running):

```bash
npm install
npm run dev
```

Then open **<http://localhost:5173>**. That's the only URL you need: Vite proxies `/api` to the backend, so the browser makes same-origin requests.

If the API isn't running, the app loads but shows "Can't reach the server" with a retry button.

Other scripts: `npm run build`, `npm run preview`, `npm run lint`. Backend details are in [backend/README.md](backend/README.md).

## Features

- **Tasks** — title, due date, priority, and notes. Check off, delete, or clear all completed at once. The list puts unfinished work first, then higher priority, then soonest due.
- **Validated forms** — inline errors that appear once you leave a field or try to submit, a live character counter, and overdue dates called out in red.
- **Filters** — all / active / done with live counts.
- **Pomodoro** — 25 minute focus blocks, 5 minute breaks, auto-switching. Each completed block is recorded by the API.
- **Stats** — to-do and done counts, percent complete, total focus sessions.

## Structure

```
src/
  App.jsx                 layout, filtering
  components/
    TaskForm.jsx          validated new-task form
    FormField.jsx         label + hint + error + aria wiring
    TaskList.jsx          list + empty state
    TaskItem.jsx          one row
    Filters.jsx           filter pills, clear done
    Pomodoro.jsx          timer
    Stats.jsx             summary tiles
  hooks/
    useForm.js            values, errors, touched, submit
    useTasks.js           API data + mutations
  lib/
    api.js                fetch client
    validators.js         reusable validation rules

backend/
  app/
    main.py               app, CORS, request logging
    schemas.py            Pydantic models (validation lives here)
    repository.py         storage interfaces + in-memory impls
    json_store.py         JSON-file storage
    deps.py               picks which storage the app uses
    routers/              tasks, focus sessions
  tests/                  59 tests
  data/db.json            your local data (gitignored)
```

## How it fits together

**Validation is defined twice, on purpose.** `src/lib/validators.js` gives instant feedback in the browser; `backend/app/schemas.py` is what actually protects the data, since anything can POST to the API. If a request slips past the client rules, the server returns `422` and `api.js` maps the errors back onto the right inputs.

**Storage is swappable.** Routers depend on the abstract interfaces in `repository.py`, never on a concrete class. Moving to a real database means adding one implementation and editing `deps.py`.

**The timer tracks an absolute deadline** rather than decrementing each tick, so it stays accurate when the browser throttles a background tab.

## Troubleshooting

**"Can't reach the server" in the app.** The API isn't running, or isn't on port 8000. Check with `curl http://127.0.0.1:8000/api/health` — it should return `{"status":"ok",...}`. Start it with terminal 1 above, then hit Retry.

**`Address already in use` when starting the API.** Something already holds port 8000. Find it with `lsof -i :8000`, then either stop it or run on another port — but if you change the port, update the proxy target in `vite.config.js` to match.

**Tasks don't survive a restart.** Check where the API is writing: `curl http://127.0.0.1:8000/api/health` reports the exact path. If `FOCUS_DB_PATH` is set in that shell it overrides the default `backend/data/db.json`.

**The form rejects a title that looks fine.** Titles must be at least 10 characters. The rule lives in `src/components/TaskForm.jsx` (client) and `backend/app/schemas.py` (server) — change both, or the server will reject what the browser accepts.

**A `422` in the browser console.** The server rejected the request body. The response `detail` names the offending field; the form shows the message inline. This is expected when a payload skips the client-side rules.

**`npm run dev` fails with an engine/version error.** Your Node is older than Vite 8 requires — see Prerequisites.

**The task list is empty but `db.json` has tasks.** If a row is malformed (say, after a hand-edit), the API skips that row and prints `skipping unreadable task row` rather than failing the whole request. Check the API terminal.

**Experimenting with the API directly?** Point it at a scratch file first — `FOCUS_DB_PATH=/tmp/scratch.json .venv/bin/uvicorn app.main:app --port 8001` — so a stray `DELETE /api/tasks/done` can't wipe real tasks. It deletes every completed task at once, with no undo.
