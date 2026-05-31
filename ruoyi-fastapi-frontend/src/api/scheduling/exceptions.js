import http from '@/api/scheduling'

export function fetchExceptions(params) {
  return http.get('/scheduling/api/exceptions/', { params })
}

export function fetchExceptionPartLinks(params) {
  return http.get('/scheduling/api/exceptions/parts/', { params })
}

export function backfillExceptionMachineStatus(payload) {
  return http.post('/scheduling/api/exceptions/backfill-machine-status/', payload)
}

export function createException(payload) {
  return http.post('/scheduling/api/exceptions/', payload)
}

export function handleException(payload) {
  return http.post('/scheduling/api/exception-handle/', payload)
}

export function updateException(payload) {
  return http.post('/scheduling/api/exceptions/update/', payload)
}

