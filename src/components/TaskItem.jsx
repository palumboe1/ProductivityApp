export default function TaskItem({ task, onToggle, onDelete }) {
  return (
    <li className={`task-item ${task.done ? 'is-done' : ''}`}>
      <label className="task-item__main">
        <input
          type="checkbox"
          checked={task.done}
          onChange={() => onToggle(task.id)}
        />
        <span className="task-item__text">{task.text}</span>
      </label>
      <span className={`badge badge--${task.priority}`}>{task.priority}</span>
      <button
        className="task-item__delete"
        onClick={() => onDelete(task.id)}
        aria-label={`Delete "${task.text}"`}
      >
        ×
      </button>
    </li>
  )
}
