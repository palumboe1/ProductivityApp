import { useCallback, useEffect, useState } from 'react'
import { api } from '../lib/api'

/**
 * Owns the task list and every mutation against the API.
 *
 * The server is the source of truth: mutations re-fetch afterwards so ordering
 * always matches the server's rules rather than being re-derived here. Toggling
 * is applied optimistically first, since waiting on a round-trip to tick a
 * checkbox feels broken.
 */
export function useTasks() {
  const [tasks, setTasks] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const refresh = useCallback(async () => {
    try {
      setTasks(await api.listTasks())
      setError(null)
    } catch (err) {
      setError(err)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  const addTask = useCallback(
    async (values) => {
      // Errors propagate: TaskForm turns a 422 into inline field messages.
      await api.createTask(values)
      await refresh()
    },
    [refresh],
  )

  const toggleTask = useCallback(
    async (id) => {
      const target = tasks.find((t) => t.id === id)
      if (!target) return

      const next = !target.done
      setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, done: next } : t)))
      try {
        await api.updateTask(id, { done: next })
        await refresh()
      } catch (err) {
        setError(err)
        await refresh() // roll back to whatever the server actually has
      }
    },
    [refresh, tasks],
  )

  const deleteTask = useCallback(
    async (id) => {
      setTasks((prev) => prev.filter((t) => t.id !== id))
      try {
        await api.deleteTask(id)
        await refresh()
      } catch (err) {
        setError(err)
        await refresh()
      }
    },
    [refresh],
  )

  const clearDone = useCallback(async () => {
    try {
      await api.clearDone()
      await refresh()
    } catch (err) {
      setError(err)
    }
  }, [refresh])

  return { tasks, loading, error, refresh, addTask, toggleTask, deleteTask, clearDone }
}

/** Completed Pomodoro focus blocks, counted server-side. */
export function useFocusSessions() {
  const [sessions, setSessions] = useState(0)

  useEffect(() => {
    let cancelled = false
    api
      .getFocusSessions()
      .then((data) => {
        if (!cancelled) setSessions(data.count)
      })
      .catch(() => {
        // A missing session count shouldn't block the whole app; the task list
        // surfaces connection problems already.
      })
    return () => {
      cancelled = true
    }
  }, [])

  const recordSession = useCallback(async () => {
    setSessions((n) => n + 1) // optimistic: the timer just finished, show it
    try {
      const data = await api.recordFocusSession()
      setSessions(data.count)
    } catch {
      setSessions((n) => Math.max(0, n - 1))
    }
  }, [])

  return { sessions, recordSession }
}
