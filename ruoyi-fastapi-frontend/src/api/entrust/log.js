import request from '@/utils/request'

export function getLogList(params) {
  return request({ url: '/entrust/log/list', method: 'get', params })
}

export function getOrderLogs(orderId) {
  return request({ url: `/entrust/log/order/${orderId}`, method: 'get' })
}
