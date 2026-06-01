import http from '@/api/scheduling'
import adminRequest from '@/utils/request'

export function fetchOutsourceBatchCandidates(params) {
  return http.get('/scheduling/api/outsource-batch/candidates/', {
    params,
    timeout: 15000,
  })
}

export function createOutsourceBatch(payload) {
  return http.post('/scheduling/api/outsource-batch/create/', payload, {
    timeout: 20000,
  })
}

export function fetchDashboardOverview() {
  return http.get('/scheduling/api/dashboard/overview/', {
    timeout: 10000,
  })
}

export function fetchDashboardOrders(params) {
  return http.get('/scheduling/api/dashboard/orders/', {
    params,
    timeout: 10000,
  })
}

export function runDashboardOrderAction(payload) {
  return adminRequest({
    url: '/scheduling/api/dashboard/order-action/',
    method: 'post',
    data: payload,
  }).then((response) => ({ data: response }))
}
