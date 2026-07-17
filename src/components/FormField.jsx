/**
 * Wraps one input with its label, hint, and error message, and wires up the
 * aria-* attributes a screen reader needs. `children` is a render prop: it
 * receives the props that must land on the actual input element.
 */
export default function FormField({
  label,
  name,
  hint,
  hintTone = 'muted',
  error,
  children,
}) {
  const errorId = `${name}-error`
  const hintId = `${name}-hint`
  const describedBy =
    [error ? errorId : null, hint ? hintId : null].filter(Boolean).join(' ') || undefined

  return (
    <div className={`field ${error ? 'field--invalid' : ''}`}>
      <div className="field__head">
        <label htmlFor={name}>{label}</label>
        {hint && (
          <span id={hintId} className={`field__hint field__hint--${hintTone}`}>
            {hint}
          </span>
        )}
      </div>

      {children({
        id: name,
        name,
        'aria-invalid': error ? true : undefined,
        'aria-describedby': describedBy,
      })}

      {error && (
        <p id={errorId} className="field__error" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
