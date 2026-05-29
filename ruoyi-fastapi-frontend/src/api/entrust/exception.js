import request from '@/utils/request'

export function listExceptions(query) {
  return request({ url: '/entrust/exception/list', method: 'get', params: query })
}

export function createException(data) {
  return request({ url: '/entrust/exception', method: 'post', data })
}

export function resolveException(exceptionId, resolution) {
  return request({ url: `/entrust/exception/${exceptionId}/resolve`, method: 'put', params: { resolution } })
}

export function getOrdersForSelect() {
  return request({ url: '/entrust/exception/orders-for-select', method: 'get' })
}
