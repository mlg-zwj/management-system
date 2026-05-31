import http from '@/api/scheduling'

export function fetchUrgentOrders() {
  return http.get('/scheduling/api/urgent-orders/')
}

export function scheduleUrgentOrder(payload) {
  return http.post('/scheduling/api/urgent-order/schedule/', payload)
}

export function evaluateInsertionImpact(payload) {
  return http.post('/scheduling/api/insertion-impact/', payload)
}

