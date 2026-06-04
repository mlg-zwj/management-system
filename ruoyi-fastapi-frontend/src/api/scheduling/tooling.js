import http from '@/api/scheduling'

export function fetchToolingOverview() {
  return http.get('/scheduling/api/tooling/overview/')
}

export function fetchToolingRequirements(params) {
  return http.get('/scheduling/api/tooling/requirements/', { params })
}

export function saveToolingRequirement(payload) {
  return http.post('/scheduling/api/tooling/requirements/', payload)
}

export function fetchToolingProfiles(params) {
  return http.get('/scheduling/api/tooling/profiles/', { params })
}

export function saveToolingProfile(payload) {
  return http.post('/scheduling/api/tooling/profiles/', payload)
}

export function fetchToolingSetups(params) {
  return http.get('/scheduling/api/tooling/setups/', { params })
}

export function saveToolingSetup(payload) {
  return http.post('/scheduling/api/tooling/setups/', payload)
}

export function runToolingSetupAction(payload) {
  return http.post('/scheduling/api/tooling/setups/', payload)
}

export function fetchToolingLibrary(params) {
  return http.get('/scheduling/api/tooling/library/', { params })
}

