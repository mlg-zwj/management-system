function getRuntimeContext() {
  if (typeof window === 'undefined') return {}
  return window.__FREPPLE_CONTEXT__ || {}
}

function normalizeLeadingSlash(path) {
  const text = String(path || '').trim()
  if (!text) return '/'
  return text.startsWith('/') ? text : `/${text}`
}

function stripTrailingSlash(path) {
  const text = String(path || '').trim()
  if (!text || text === '/') return ''
  return text.replace(/\/+$/, '')
}

function derivePrefixFromPath(pathname) {
  const path = String(pathname || '').trim()
  if (!path) return ''

  const vueIndex = path.indexOf('/vue')
  if (vueIndex > 0) {
    return stripTrailingSlash(path.slice(0, vueIndex))
  }

  return ''
}

export function getScenarioPrefix() {
  const contextPrefix = stripTrailingSlash(getRuntimeContext().prefix || '')
  if (contextPrefix) return contextPrefix

  if (typeof window === 'undefined') return ''
  return derivePrefixFromPath(window.location.pathname)
}

export function buildPrefixedPath(path) {
  if (/^https?:\/\//i.test(String(path || ''))) return path

  const normalizedPath = normalizeLeadingSlash(path)
  const prefix = getScenarioPrefix()
  if (!prefix) return normalizedPath
  if (normalizedPath === prefix || normalizedPath.startsWith(`${prefix}/`)) return normalizedPath
  return `${prefix}${normalizedPath}`
}

export function getVueBasePath() {
  const contextVueBase = stripTrailingSlash(getRuntimeContext().vueBase || '')
  if (contextVueBase) return contextVueBase
  return ''
}

export function buildVueRoutePath(path = '/') {
  if (/^https?:\/\//i.test(String(path || ''))) return path

  const vueBase = getVueBasePath()
  let normalizedPath = normalizeLeadingSlash(path)

  if (normalizedPath === vueBase || normalizedPath.startsWith(`${vueBase}/`)) {
    return normalizedPath
  }

  if (!vueBase) return normalizedPath
  if (normalizedPath === '/vue') return `${vueBase}/`
  if (normalizedPath.startsWith('/vue/')) {
    normalizedPath = normalizedPath.slice('/vue'.length)
  }

  if (normalizedPath === '/') return `${vueBase}/`
  return `${vueBase}${normalizedPath}`
}

export function getCurrentAppPath() {
  if (typeof window === 'undefined') return buildVueRoutePath('/')
  return `${window.location.pathname}${window.location.search}${window.location.hash}`
}

export function buildLoginUrl(nextPath = getCurrentAppPath()) {
  const loginUrl = new URL(buildPrefixedPath('/data/login/'), window.location.origin)
  if (nextPath) {
    loginUrl.searchParams.set('next', nextPath)
  }
  return `${loginUrl.pathname}${loginUrl.search}${loginUrl.hash}`
}

export function buildLogoutUrl(nextPath = buildVueRoutePath('/')) {
  const logoutUrl = new URL(buildPrefixedPath('/data/logout/'), window.location.origin)
  if (nextPath) {
    logoutUrl.searchParams.set('next', nextPath)
  }
  return `${logoutUrl.pathname}${logoutUrl.search}${logoutUrl.hash}`
}

export function getCsrfToken() {
  if (typeof document === 'undefined') return ''
  const match = document.cookie.match(/csrftoken=([^;]+)/)
  return match ? match[1] : ''
}

export function getCurrentUser() {
  const contextUser = getRuntimeContext().user
  if (contextUser) return contextUser

  if (typeof window === 'undefined') return null
  return window.__FREPPLE_USER__ || window.__APP_USER__ || null
}

export function getCurrentUsername(fallback = '') {
  const user = getCurrentUser()
  const username = String(user?.username || user?.name || '').trim()
  return username || fallback
}
