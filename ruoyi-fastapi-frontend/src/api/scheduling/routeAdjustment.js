import http from '@/api/scheduling'

export function fetchRouteAdjustmentHistory(params) {
  return http.get('/scheduling/api/route-adjustment/history/', { params })
}

export function fetchRouteAdjustmentDetail(params) {
  return http.get('/scheduling/api/route-adjustment/detail/', { params })
}

export function fetchRouteAdjustmentWorkOrders(params) {
  return http.get('/scheduling/api/route-adjustment/work-orders/', { params })
}

export function initializeRouteAdjustment(payload) {
  return http.post('/scheduling/api/route-adjustment/init/', payload)
}

export function previewRouteAdjustment(payload) {
  return http.post('/scheduling/api/route-adjustment/preview/', payload)
}

export function applyRouteAdjustment(payload) {
  return http.post('/scheduling/api/route-adjustment/apply/', payload)
}

export function deleteRouteAdjustmentHistory(payload) {
  return http.post('/scheduling/api/route-adjustment/history/delete/', payload)
}

export function undoRouteAdjustmentHistory(payload) {
  return http.post('/scheduling/api/route-adjustment/history/undo/', payload)
}

