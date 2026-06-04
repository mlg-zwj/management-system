import axios from 'axios'
import NProgress from 'nprogress'
import { buildLoginUrl, getCsrfToken as readCsrfToken } from '@/utils/schedulingAppPaths'

const http = axios.create({
  baseURL: '',
  timeout: 60000,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
})

function getCsrfToken() {
  return readCsrfToken()
}

http.interceptors.request.use((config) => {
  NProgress.start()
  config.headers['X-CSRFToken'] = getCsrfToken()
  return config
})

http.interceptors.response.use(
  (res) => {
    NProgress.done()
    return res
  },
  (err) => {
    NProgress.done()
    if (err.response?.status === 401) {
      window.location.href = buildLoginUrl()
    }
    return Promise.reject(err)
  }
)

// Generic REST API for any model
export function listRecords(apiPath, params = {}) {
  return http.get(`/api/${apiPath}/`, { params: { format: 'json', ...params } })
}

export function getRecord(apiPath, pk) {
  return http.get(`/api/${apiPath}/${encodeURIComponent(pk)}/`, { params: { format: 'json' } })
}

export function describeRecord(apiPath) {
  return http.options(`/api/${apiPath}/`)
}

export function createRecord(apiPath, data) {
  return http.post(`/api/${apiPath}/`, data)
}

export function updateRecord(apiPath, pk, data) {
  return http.patch(`/api/${apiPath}/${encodeURIComponent(pk)}/`, data)
}

export function deleteRecord(apiPath, pk) {
  return http.delete(`/api/${apiPath}/${encodeURIComponent(pk)}/`)
}

export default http

