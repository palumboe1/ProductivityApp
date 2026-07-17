import { useCallback, useMemo, useState } from 'react'
import Filters from './components/Filters'
import Pomodoro from './components/Pomodoro'
import Stats from './components/Stats'
import TaskInput from './components/TaskInput'
import TaskList from './components/TaskList'
import { useLocalStorage } from './hooks/useLocalStorage'
import './App.css'

const PRIORITY_ORDER = { high: 0, medium: 1, low: 2 }

export default function App() {
  const [tasks, setTasks] = useLocalStorage('tasks', [])
  const [sessions, setSessions] = useLocalStorage('focusSessions', 0)
  const [filter, setFilter] = useState('all')

  function addTask(text, priority) {
    setTasks((prev) => [
      { id: crypto.randomUUID(), text, priority, done: false },
      ...prev,
    ])
  }

  function toggleTask(id) {
    setTasks((prev) =>
      prev.map((task) => (task.id === id ? { ...task, done: !task.done } : task)),
    )
  }

  function deleteTask(id) {
    setTasks((prev) => prev.filter((task) => task.id !== id))
  }

  function clearDone() {
    setTasks((prev) => prev.filter((task) => !task.done))
  }

  const handleFocusComplete = useCallback(
    () => setSessions((n) => n + 1),
    [setSessions],
  )

  const counts = useMemo(
    () => ({
      all: tasks.length,
      active: tasks.filter((t) => !t.done).length,
      done: tasks.filter((t) => t.done).length,
    }),
    [tasks],
  )

  const visibleTasks = useMemo(() => {
    const matches = tasks.filter((task) => {
      if (filter === 'active') return !task.done
      if (filter === 'done') return task.done
      return true
    })
    // Unfinished work first, then by priority — done tasks sink to the bottom.
    return [...matches].sort(
      (a, b) =>
        Number(a.done) - Number(b.done) ||
        PRIORITY_ORDER[a.priority] - PRIORITY_ORDER[b.priority],
    )
  }, [tasks, filter])

  return (
    <div className="app">
      <header className="header">
        <h1>Focus</h1>
        <p className="header__sub">Plan the work, then work the plan.</p>
      </header>

      <Stats total={counts.all} done={counts.done} sessions={sessions} />

      <main className="layout">
        <section className="tasks card">
          <TaskInput onAdd={addTask} />
          <Filters
            current={filter}
            onChange={setFilter}
            counts={counts}
            onClearDone={clearDone}
          />
          <TaskList
            tasks={visibleTasks}
            onToggle={toggleTask}
            onDelete={deleteTask}
          />
        </section>

        <Pomodoro onFocusComplete={handleFocusComplete} />
      </main>
    </div>
  )
}
