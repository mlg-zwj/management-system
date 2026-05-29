import request from '@/utils/request'

export function getProgressList(params) {
  return request({ url: '/entrust/production/list', method: 'get', params })
}

export function getOrdersForSelect() {
  return request({ url: '/entrust/production/orders-for-select', method: 'get' })
}

export function getOrderParts(orderId) {
  return request({ url: `/entrust/production/order/${orderId}/parts`, method: 'get' })
}

export function reportProgress(data) {
  return request({ url: '/entrust/production/report', method: 'post', data })
}

export function batchReportProgress(data) {
  return request({ url: '/entrust/production/batch-report', method: 'post', data })
}
