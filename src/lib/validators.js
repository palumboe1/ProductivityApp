/**
 * A rule takes (value, allValues) and returns an error string, or null when valid.
 * Rules compose: the first one to return a string wins.
 */

export function todayISO() {
  const now = new Date()
  const localMs = now.getTime() - now.getTimezoneOffset() * 60000
  return new Date(localMs).toISOString().slice(0, 10)
}

export const required =
  (label = 'This field') =>
  (value) =>
    String(value ?? '').trim() ? null : `${label} is required.`

export const maxLength =
  (limit, label = 'This field') =>
  (value) =>
    String(value ?? '').length <= limit
      ? null
      : `${label} must be ${limit} characters or fewer (currently ${String(value).length}).`

export const minLength =
  (limit, label = 'This field') =>
  (value) =>
    !String(value ?? '').trim() || String(value).trim().length >= limit
      ? null
      : `${label} must be at least ${limit} characters.`

export const oneOf =
  (allowed, label = 'This field') =>
  (value) =>
    allowed.includes(value) ? null : `${label} must be one of: ${allowed.join(', ')}.`

export const isDate =
  (label = 'Date') =>
  (value) =>
    !value || !Number.isNaN(Date.parse(value)) ? null : `${label} is not a valid date.`

export const notInPast =
  (label = 'Date') =>
  (value) =>
    !value || value >= todayISO() ? null : `${label} can't be in the past.`

export const notAfter =
  (isoDate, label = 'Date') =>
  (value) =>
    !value || value <= isoDate ? null : `${label} is too far out.`
