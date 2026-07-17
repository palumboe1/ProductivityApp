import { useCallback } from 'react'
import { useForm } from '../hooks/useForm'
import {
  isDate,
  maxLength,
  minLength,
  notInPast,
  oneOf,
  required,
  todayISO,
} from '../lib/validators'
import FormField from './FormField'

const PRIORITIES = ['low', 'medium', 'high']
const NOTES_LIMIT = 200

const INITIAL = { title: '', dueDate: '', priority: 'medium', notes: '' }

const VALIDATE = {
  title: [required('Title'), minLength(10, 'Title'), maxLength(80, 'Title')],
  dueDate: [isDate('Due date'), notInPast('Due date')],
  priority: [required('Priority'), oneOf(PRIORITIES, 'Priority')],
  notes: [maxLength(NOTES_LIMIT, 'Notes')],
}

export default function TaskForm({ onAdd }) {
  const handleValidSubmit = useCallback(
    async (values, { reset }) => {
      // Throws on failure; useForm catches it and surfaces the message. Only
      // reset once the server has actually accepted the task, so a failed
      // submit doesn't wipe what the user typed.
      await onAdd({
        title: values.title.trim(),
        priority: values.priority,
        dueDate: values.dueDate || null,
        notes: values.notes.trim(),
      })
      reset()
    },
    [onAdd],
  )

  const {
    values,
    errors,
    showError,
    handleChange,
    handleBlur,
    handleSubmit,
    isValid,
    submitting,
    formError,
  } = useForm({ initialValues: INITIAL, validate: VALIDATE, onSubmit: handleValidSubmit })

  const notesLeft = NOTES_LIMIT - values.notes.length

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <FormField label="Title" name="title" error={showError('title') && errors.title}>
        {(props) => (
          <input
            {...props}
            type="text"
            value={values.title}
            onChange={handleChange}
            onBlur={handleBlur}
            placeholder="What needs doing?"
            autoFocus
          />
        )}
      </FormField>

      <div className="form__row">
        <FormField
          label="Due date"
          name="dueDate"
          hint="Optional"
          error={showError('dueDate') && errors.dueDate}
        >
          {(props) => (
            <input
              {...props}
              type="date"
              value={values.dueDate}
              onChange={handleChange}
              onBlur={handleBlur}
              min={todayISO()}
            />
          )}
        </FormField>

        <FormField
          label="Priority"
          name="priority"
          error={showError('priority') && errors.priority}
        >
          {(props) => (
            <select
              {...props}
              value={values.priority}
              onChange={handleChange}
              onBlur={handleBlur}
            >
              {PRIORITIES.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
          )}
        </FormField>
      </div>

      <FormField
        label="Notes"
        name="notes"
        hint={
          notesLeft >= 0 ? `${notesLeft} characters left` : `${-notesLeft} over the limit`
        }
        hintTone={notesLeft < 0 ? 'danger' : 'muted'}
        error={showError('notes') && errors.notes}
      >
        {(props) => (
          <textarea
            {...props}
            rows={2}
            value={values.notes}
            onChange={handleChange}
            onBlur={handleBlur}
            placeholder="Any extra detail…"
          />
        )}
      </FormField>

      {formError && (
        <p className="form__error" role="alert">
          {formError}
        </p>
      )}

      <div className="form__actions">
        <button
          type="submit"
          className="btn btn--primary"
          aria-disabled={!isValid || submitting}
          disabled={submitting}
        >
          {submitting ? 'Adding…' : 'Add task'}
        </button>
      </div>
    </form>
  )
}
