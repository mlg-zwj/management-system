import http from '@/api/scheduling'

export function fetchProductionMonitorData() {
  return http.get('/scheduling/api/monitor/data/')
}

