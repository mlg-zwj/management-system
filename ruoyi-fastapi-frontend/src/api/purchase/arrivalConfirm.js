import request from '@/utils/request'

export function listPurchaseArrivalConfirm(query) {
  return request({
    url: '/purchase/arrival-confirm/list',
    method: 'get',
    params: query
  })
}

export function getPurchaseArrivalConfirmDetail(deliveryId) {
  return request({
    url: '/purchase/arrival-confirm/' + deliveryId,
    method: 'get'
  })
}

export function confirmPurchaseArrival(deliveryId, data) {
  return request({
    url: '/purchase/arrival-confirm/' + deliveryId + '/confirm',
    method: 'post',
    data
  })
}
