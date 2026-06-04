import http from '@/api/scheduling'

export function fetchSchedulingLinkState() {
  return http.get('/scheduling/api/link-state/')
}

