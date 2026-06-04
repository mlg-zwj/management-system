import http from '@/api/scheduling'

export function fetchPreplanSessions(params) {
  return http.get('/scheduling/api/preplan/sessions/', { params })
}

export function fetchPreplanResult(sessionId) {
  return http.get('/scheduling/api/preplan/result/', {
    params: { session_id: sessionId },
  })
}

export function recommendPreplanMode(payload) {
  return http.post('/scheduling/api/preplan/recommend-mode/', payload)
}

export function previewPreplan(payload) {
  return http.post('/scheduling/api/preplan/preview/', payload)
}

export function recalcPreplan(payload) {
  return http.post('/scheduling/api/preplan/recalc/', payload)
}

export function discardPreplan(payload) {
  return http.post('/scheduling/api/preplan/discard/', payload)
}

