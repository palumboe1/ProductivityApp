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
 * Errors are derived from values rather than stored in state, so they can never
 * drift out of sync with what's in the inputs.
 *
 * Define `validate` outside your component (or memoize it) so it stays stable.
 */
export function useForm({ initialValues, validate = {}, onSubmit }) {
  const [values, setValues] = useState(initialValues)
  const [touched, setTouched] = useState({})
  const [submitAttempted, setSubmitAttempted] = useState(false)

  const errors = useMemo(() => {
    const found = {}
    for (const [field, rules] of Object.entries(validate)) {
      const error = firstError(rules, values[field], values)
      if (error) found[field] = error
    }
    return found
  }, [values, validate])

  const isValid = Object.keys(errors).length === 0

  const setValue = useCallback((name, value) => {
    setValues((prev) => ({ ...prev, [name]: value }))
  }, [])

  const handleChange = useCallback((event) => {
    const { name, type, value, checked } = event.target
    setValues((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }))
  }, [])

  const handleBlur = useCallback((event) => {
    const { name } = event.target
    setTouched((prev) => ({ ...prev, [name]: true }))
  }, [])

  const reset = useCallback(
    (next = initialValues) => {
      setValues(next)
      setTouched({})
      setSubmitAttempted(false)
    },
    [initialValues],
  )

  const handleSubmit = useCallback(
    (event) => {
      event?.preventDefault()
      setSubmitAttempted(true)
      if (Object.keys(errors).length > 0) {
        // Surface every problem at once rather than one field at a time.
        setTouched(Object.fromEntries(Object.keys(validate).map((f) => [f, true])))
        return
      }
      onSubmit(values, { reset })
    },
    [errors, onSubmit, reset, validate, values],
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
    submitAttempted,
    showError,
    setValue,
    handleChange,
    handleBlur,
    handleSubmit,
    reset,
  }
}
