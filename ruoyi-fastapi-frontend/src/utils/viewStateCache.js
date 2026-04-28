import cache from '@/plugins/cache'

const VIEW_STATE_PREFIX = 'view-state:'
const VIEW_DIRTY_PREFIX = 'view-state-dirty:'

export function loadViewState(key, options = {}) {
  const { maxAge = 0 } = options
  const payload = cache.session.getJSON(`${VIEW_STATE_PREFIX}${key}`)
  if (!payload || typeof payload !== 'object') {
    return null
  }
  const timestamp = Number(payload.timestamp || 0)
  if (maxAge > 0 && timestamp > 0 && Date.now() - timestamp > maxAge) {
    return null
  }
  return payload.data ?? null
}

export function saveViewState(key, data) {
  try {
    cache.session.setJSON(`${VIEW_STATE_PREFIX}${key}`, {
      timestamp: Date.now(),
      data,
    })
    clearViewStateDirty(key)
  } catch (error) {
    clearViewState(key)
  }
}

export function clearViewState(key) {
  cache.session.remove(`${VIEW_STATE_PREFIX}${key}`)
}

export function markViewStateDirty(key) {
  cache.session.set(`${VIEW_DIRTY_PREFIX}${key}`, '1')
}

export function clearViewStateDirty(key) {
  cache.session.remove(`${VIEW_DIRTY_PREFIX}${key}`)
}

export function isViewStateDirty(key) {
  return cache.session.get(`${VIEW_DIRTY_PREFIX}${key}`) === '1'
}
