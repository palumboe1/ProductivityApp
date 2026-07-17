/**
 * Thin client for the Focus API.
 *
 * Requests go to /api and Vite proxies them to the FastAPI server (see
 * vite.config.js), so these are same-origin calls.
 */

const BASE = '/api'

export class ApiError extends Error {
  constructor(message, { status = 0, fieldErrors = {} } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    /** @type {Record<string, string>} field name → message, from a 422 */
    this.fieldErrors = fieldErrors
  }
}

/**
 * FastAPI reports validation problems as:
 *   {detail: [{loc: ['body', 'title'], msg: '...', type: '...'}]}
 * Flatten that into {title: '...'} so a form can show them inline.
 */
function toFieldErrors(detail) {
  if (!Array.isArray(detail)) return {}
  const errors = {}
  for (const item of detail) {
    const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : null
    if (field && field !== 'body' && !errors[field]) {
      errors[field] = item.msg?.replace(/^Value error,\s*/, '') ?? 'Invalid value.'
    }
  }
  return errors
}

async function request(path, { method = 'GET', body } = {}) {
  let response
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch (cause) {
    // fetch only rejects on network-level failure — usually the API being down.
    throw new ApiError('Can’t reach the server. Is the backend running?', { cause })
  }

  if (response.status === 204) return null

  const payload = await response.json().catch(() => null)

  if (!response.ok) {
    const fieldErrors = toFieldErrors(payload?.detail)
    const message =
      Object.values(fieldErrors)[0] ??
      (typeof payload?.detail === 'string' ? payload.detail : null) ??
      `Request failed (${response.status})`
    throw new ApiError(message, { status: response.status, fieldErrors })
  }

  return payload
}

export const api = {
  listTasks: (status = 'all') => request(`/tasks?status=${encodeURIComponent(status)}`),
  createTask: (task) => request('/tasks', { method: 'POST', body: task }),
  updateTask: (id, changes) =>
    request(`/tasks/${encodeURIComponent(id)}`, { method: 'PATCH', body: changes }),
  deleteTask: (id) => request(`/tasks/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  clearDone: () => request('/tasks/done', { method: 'DELETE' }),
  getFocusSessions: () => request('/focus-sessions'),
  recordFocusSession: () => request('/focus-sessions', { method: 'POST' }),
}
