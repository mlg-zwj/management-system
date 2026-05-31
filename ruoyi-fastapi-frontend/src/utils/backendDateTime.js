const DISPLAY_TIME_ZONE = 'Asia/Shanghai'

const dateTimeFormatterMinute = new Intl.DateTimeFormat('sv-SE', {
  timeZone: DISPLAY_TIME_ZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

const dateTimeFormatterSecond = new Intl.DateTimeFormat('sv-SE', {
  timeZone: DISPLAY_TIME_ZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hourCycle: 'h23',
})

const dateFormatter = new Intl.DateTimeFormat('sv-SE', {
  timeZone: DISPLAY_TIME_ZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

function formatParts(formatter, date) {
  const formatted = {}
  for (const part of formatter.formatToParts(date)) {
    if (part.type !== 'literal') {
      formatted[part.type] = part.value
    }
  }
  return formatted
}

export function parseBackendDateValue(value) {
  if (value == null || value === '') return null
  if (value instanceof Date) {
    return Number.isNaN(value.getTime()) ? null : value
  }
  if (typeof value === 'number') {
    const numericDate = new Date(value)
    return Number.isNaN(numericDate.getTime()) ? null : numericDate
  }

  const rawValue = String(value).trim()
  if (!rawValue) return null

  const normalizedValue = rawValue.replace(' ', 'T')
  if (!/(?:[+-]\d\d:\d\d|Z)$/i.test(normalizedValue)) {
    return null
  }

  const parsedDate = new Date(normalizedValue)
  return Number.isNaN(parsedDate.getTime()) ? null : parsedDate
}

export function formatBackendDateTime(value, { withSeconds = true } = {}) {
  if (!value) return '-'

  const rawValue = String(value).trim()
  const normalizedValue = rawValue.replace('T', ' ')

  const parsedDate = parseBackendDateValue(value)
  if (!parsedDate) {
    const trimmed = normalizedValue
      .replace(/\.\d+$/, '')
      .replace(/(?:[+-]\d\d:\d\d|Z)$/, '')
    if (withSeconds) return trimmed
    return trimmed.replace(/:\d{2}$/, '')
  }

  const parts = formatParts(withSeconds ? dateTimeFormatterSecond : dateTimeFormatterMinute, parsedDate)
  if (withSeconds) {
    return `${parts.year}-${parts.month}-${parts.day} ${parts.hour}:${parts.minute}:${parts.second}`
  }
  return `${parts.year}-${parts.month}-${parts.day} ${parts.hour}:${parts.minute}`
}

export function formatBackendDate(value) {
  if (!value) return '-'

  const rawValue = String(value).trim()
  if (/^\d{4}-\d{2}-\d{2}$/.test(rawValue)) {
    return rawValue
  }

  const parsedDate = parseBackendDateValue(value)
  if (!parsedDate) {
    return rawValue.replace('T', ' ').slice(0, 10)
  }

  const parts = formatParts(dateFormatter, parsedDate)
  return `${parts.year}-${parts.month}-${parts.day}`
}

export { DISPLAY_TIME_ZONE }
