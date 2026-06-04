import http from '@/api/scheduling'

export { fetchPreplanSessions, fetchPreplanResult } from './preplan'

export function fetchGanttPlan() {
  return http.get('/scheduling/api/gantt/plan/')
}

export function fetchGanttBars(params) {
  return http.get('/scheduling/api/gantt/bars/', { params })
}

export function moveGanttOperation(payload) {
  return http.post('/scheduling/api/gantt/move/', payload)
}

