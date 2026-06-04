export const SCHEDULING_CONTEXT_KEYS = [
  'project',
  'mold',
  'part',
  'process',
  'order',
  'resource',
  'preplan_session',
  'work_id',
  'tab',
  'search',
  'q',
]

export function normalizeQueryValue(value) {
  const rawValue = Array.isArray(value) ? value[0] : value
  if (rawValue == null) {
    return undefined
  }
  const normalized = String(rawValue).trim()
  return normalized ? normalized : undefined
}

function normalizeQueryObject(query = {}) {
  const normalized = {}
  Object.entries(query || {}).forEach(([key, value]) => {
    const normalizedValue = normalizeQueryValue(value)
    if (normalizedValue !== undefined) {
      normalized[key] = normalizedValue
    }
  })
  return normalized
}

function shallowEqualQuery(left = {}, right = {}) {
  const leftKeys = Object.keys(left)
  const rightKeys = Object.keys(right)
  if (leftKeys.length !== rightKeys.length) {
    return false
  }
  return leftKeys.every((key) => left[key] === right[key])
}

export function pickSchedulingContext(query = {}, extraKeys = []) {
  const keys = [...new Set([...SCHEDULING_CONTEXT_KEYS, ...extraKeys])]
  const context = {}
  keys.forEach((key) => {
    const value = normalizeQueryValue(query[key])
    if (value !== undefined) {
      context[key] = value
    }
  })
  return context
}

export function buildMergedQuery(currentQuery = {}, partialQuery = {}) {
  const merged = { ...normalizeQueryObject(currentQuery) }
  Object.entries(partialQuery || {}).forEach(([key, value]) => {
    const normalizedValue = normalizeQueryValue(value)
    if (normalizedValue === undefined) {
      delete merged[key]
    } else {
      merged[key] = normalizedValue
    }
  })
  return merged
}

export function replaceRouteQuery(router, route, partialQuery = {}) {
  const currentQuery = normalizeQueryObject(route?.query || {})
  const nextQuery = buildMergedQuery(currentQuery, partialQuery)
  if (shallowEqualQuery(currentQuery, nextQuery)) {
    return Promise.resolve()
  }
  return router.replace({ query: nextQuery }).catch(() => {})
}

export function buildContextRoute(route, path, partialQuery = {}) {
  return {
    path,
    query: buildMergedQuery(pickSchedulingContext(route?.query || {}), partialQuery),
  }
}
