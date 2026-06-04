import http from '@/api/scheduling'

export function fetchBusinessMolds() {
  return http.get('/scheduling/api/business/molds/')
}

export function fetchBusinessTasks(params) {
  return http.get('/scheduling/api/business/tasks/', { params })
}

export function fetchBusinessParts(params) {
  return http.get('/scheduling/api/business/parts/', { params })
}

