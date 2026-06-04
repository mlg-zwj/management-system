import http from '@/api/scheduling'

export function fetchDeviceRuntimeStatus(params) {
  return http.get('/scheduling/api/device-runtime-status/', { params })
}

export function fetchDeviceOutputHistory(params) {
  return http.get('/scheduling/api/device-output-history/', { params })
}

