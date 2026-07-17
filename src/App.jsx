import { useMemo, useState } from 'react'
import Filters from './components/Filters'
import Pomodoro from './components/Pomodoro'
import Stats from './components/Stats'
import TaskForm from './components/TaskForm'
import TaskList from './components/TaskList'
import { useFocusSessions, useTasks } from './hooks/useTasks'
import './App.css'

export default function App() {
  const { tasks, loading, error, refresh, addTask, toggleTask, deleteTask, clearDone } =
    useTasks()
  const { sessions, recordSession } = useFocusSessions()
  const [filter, setFilter] = useState('all')

  const counts = useMemo(
    () => ({
      all: tasks.length,
      active: tasks.filter((t) => !t.done).length,
      done: tasks.filter((t) => t.done).length,
    }),
    [tasks],
  )

  // The server returns tasks already sorted, so filtering here just narrows the
  // list without reordering it. Counts need every task, which is why all three
  // filters work off one fetch rather than re-querying ?status= each time.
  const visibleTasks = useMemo(
    () =>
      tasks.filter((task) => {
        if (filter === 'active') return !task.done
        if (filter === 'done') return task.done
        return true
      }),
    [tasks, filter],
  )

  return (
    <div className="app">
      <header className="header">
        <h1>Focus</h1>
        <p className="header__sub">Plan the work, then work the plan.</p>
      </header>

      <Stats total={counts.all} done={counts.done} sessions={sessions} />

      {error && (
        <div className="banner banner--error" role="alert">
          <span>{error.message}</span>
          <button className="banner__retry" onClick={refresh}>
            Retry
          </button>
        </div>
      )}

      <main className="layout">
        <section className="tasks card">
          <TaskForm onAdd={addTask} />
          <Filters
            current={filter}
            onChange={setFilter}
            counts={counts}
            onClearDone={clearDone}
          />
          {loading ? (
            <p className="empty">Loading tasks…</p>
          ) : (
            <TaskList
              tasks={visibleTasks}
              onToggle={toggleTask}
              onDelete={deleteTask}
            />
          )}
        </section>

        <Pomodoro onFocusComplete={recordSession} />
      </main>
    </div>
  )
}
