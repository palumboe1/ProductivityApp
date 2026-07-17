import { todayISO } from '../lib/validators'

function formatDue(iso) {
  // Parse as local time; `new Date('2026-07-20')` would be treated as UTC and can slip a day.
  const [year, month, day] = iso.split('-').map(Number)
  return new Date(year, month - 1, day).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
  })
}

export default function TaskItem({ task, onToggle, onDelete }) {
  const overdue = task.dueDate && !task.done && task.dueDate < todayISO()

  return (
    <li className={`task-item ${task.done ? 'is-done' : ''}`}>
      <input
        id={`task-${task.id}`}
        type="checkbox"
        checked={task.done}
        onChange={() => onToggle(task.id)}
      />

      <div className="task-item__body">
        <label className="task-item__text" htmlFor={`task-${task.id}`}>
          {task.title}
        </label>
        {task.notes && <p className="task-item__notes">{task.notes}</p>}
        {task.dueDate && (
          <span className={`task-item__due ${overdue ? 'is-overdue' : ''}`}>
            {overdue ? 'Overdue · ' : 'Due '}
            {formatDue(task.dueDate)}
          </span>
        )}
      </div>

      <span className={`badge badge--${task.priority}`}>{task.priority}</span>

      <button
        className="task-item__delete"
        onClick={() => onDelete(task.id)}
        aria-label={`Delete "${task.title}"`}
      >
        ×
      </button>
    </li>
  )
}
