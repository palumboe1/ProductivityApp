# Focus

A productivity app: a task list with priorities and due dates, plus a Pomodoro timer. React frontend, FastAPI backend, JSON file for storage.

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
