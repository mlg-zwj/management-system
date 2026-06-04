import http from '@/api/scheduling'

export function fetchDeviceWorkReportResources() {
  return http.get('/scheduling/api/device-work-report/resources/')
}

export function fetchDeviceWorkReport(params) {
  return http.get('/scheduling/api/device-work-report/', { params })
}

