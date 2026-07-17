# Focus

A simple productivity app: a task list with priorities plus a Pomodoro timer. Everything is saved to `localStorage`, so there's no backend or account to set up.

## Getting started

```bash
npm install
npm run dev      # http://localhost:5173
```

Other scripts: `npm run build` (production bundle into `dist/`), `npm run preview` (serve that bundle), `npm run lint`.

## Features

- **Tasks** — add with a low/medium/high priority, check off, delete. The list sorts unfinished work first, then by priority, so done items sink to the bottom.
- **Filters** — all / active / done, with live counts and a "clear done" button.
- **Pomodoro** — 25 minute focus blocks and 5 minute breaks. Completing a focus block bumps the session counter and switches to break automatically.
- **Stats** — to-do and done counts, percent complete, and total focus sessions.

## Structure

```
src/
  App.jsx              state, filtering, sorting
  components/
    TaskInput.jsx      new task form
    TaskList.jsx       list + empty state
    TaskItem.jsx       one row
    Filters.jsx        filter pills, clear done
    Pomodoro.jsx       timer
    Stats.jsx          summary tiles
  hooks/
    useLocalStorage.js state that persists
```

The timer tracks an absolute deadline rather than counting down a number each tick, so it stays accurate when the browser throttles a background tab.
