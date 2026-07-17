import { useCallback, useMemo, useState } from 'react'

function firstError(rules, value, values) {
  for (const rule of rules) {
    const error = rule(value, values)
    if (error) return error
  }
  return null
}

/**
 * Small form helper: holds values, derives errors from a rules map, and tracks
 * which fields the user has actually interacted with.
 *
 * Client-side errors are derived from values rather than stored in state, so
 * they can never drift out of sync with what's in the inputs. Server-side
 * errors (a 422 from the API) are separate: they're set after a submit and
 * cleared as soon as the offending field is edited.
 *
 * Define `validate` outside your component (or memoize it) so it stays stable.
 */
export function useForm({ initialValues, validate = {}, onSubmit }) {
  const [values, setValues] = useState(initialValues)
  const [touched, setTouched] = useState({})
  const [submitAttempted, setSubmitAttempted] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [serverErrors, setServerErrors] = useState({})
  const [formError, setFormError] = useState(null)

  const clientErrors = useMemo(() => {
    const found = {}
    for (const [field, rules] of Object.entries(validate)) {
      const error = firstError(rules, values[field], values)
      if (error) found[field] = error
    }
    return found
  }, [values, validate])

  // Client rules run first; a server message only shows where the client is happy.
  const errors = useMemo(
    () => ({ ...serverErrors, ...clientErrors }),
    [clientErrors, serverErrors],
  )

  const isValid = Object.keys(clientErrors).length === 0

  const setValue = useCallback((name, value) => {
    setValues((prev) => ({ ...prev, [name]: value }))
  }, [])

  const handleChange = useCallback((event) => {
    const { name, type, value, checked } = event.target
    setValues((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }))
    // The server rejected the old value; this is a new one, so drop the message.
    setServerErrors((prev) => (name in prev ? omit(prev, name) : prev))
  }, [])

  const handleBlur = useCallback((event) => {
    setTouched((prev) => ({ ...prev, [event.target.name]: true }))
  }, [])

  const reset = useCallback(
    (next = initialValues) => {
      setValues(next)
      setTouched({})
      setSubmitAttempted(false)
      setServerErrors({})
      setFormError(null)
    },
    [initialValues],
  )

  const handleSubmit = useCallback(
    async (event) => {
      event?.preventDefault()
      setSubmitAttempted(true)
      setFormError(null)

      if (Object.keys(clientErrors).length > 0) {
        // Surface every problem at once rather than one field at a time.
        setTouched(Object.fromEntries(Object.keys(validate).map((f) => [f, true])))
        return
      }

      setSubmitting(true)
      try {
        await onSubmit(values, { reset })
      } catch (err) {
        // A 422 carries per-field detail; anything else is a form-level problem.
        const fieldErrors = err?.fieldErrors ?? {}
        if (Object.keys(fieldErrors).length > 0) setServerErrors(fieldErrors)
        else setFormError(err?.message ?? 'Something went wrong.')
      } finally {
        setSubmitting(false)
      }
    },
    [clientErrors, onSubmit, reset, validate, values],
  )

  // An error is only worth showing once the user has left the field or tried to submit.
  const showError = useCallback(
    (name) => Boolean((touched[name] || submitAttempted) && errors[name]),
    [errors, submitAttempted, touched],
  )

  return {
    values,
    errors,
    touched,
    isValid,
    submitting,
    submitAttempted,
    formError,
    showError,
    setValue,
    handleChange,
    handleBlur,
    handleSubmit,
    reset,
  }
}

function omit(object, key) {
  const { [key]: _removed, ...rest } = object
  return rest
}
