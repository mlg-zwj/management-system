import request from '@/utils/request'

export function listPurchaseDirectDelivery(query) {
  return request({
    url: '/purchase/direct-delivery/list',
    method: 'get',
    params: query
  })
}

export function getPurchaseDirectDelivery(id) {
  return request({
    url: '/purchase/direct-delivery/' + id,
    method: 'get'
  })
}

export function addPurchaseDirectDelivery(data) {
  return request({
    url: '/purchase/direct-delivery',
    method: 'post',
    data
  })
}

export function addPurchaseDirectDeliveryBatch(data) {
  return request({
    url: '/purchase/direct-delivery/batch',
    method: 'post',
    data
  })
}

export function updatePurchaseDirectDelivery(data) {
  return request({
    url: '/purchase/direct-delivery',
    method: 'put',
    data
  })
}

export function delPurchaseDirectDelivery(id) {
  return request({
    url: '/purchase/direct-delivery/' + id,
    method: 'delete'
  })
}

export function supplierShipPurchaseDirectDelivery(id, data) {
  return request({
    url: '/purchase/direct-delivery/' + id + '/supplier-ship',
    method: 'put',
    data
  })
}

export function processorConfirmPurchaseDirectDelivery(id, data) {
  return request({
    url: '/purchase/direct-delivery/' + id + '/processor-confirm',
    method: 'put',
    data
  })
}

export function companyConfirmPurchaseDirectDelivery(id, data) {
  return request({
    url: '/purchase/direct-delivery/' + id + '/company-confirm',
    method: 'put',
    data
  })
}

export function createPurchaseDirectDeliveryVirtualInbound(id) {
  return request({
    url: '/purchase/direct-delivery/' + id + '/virtual-inbound',
    method: 'post'
  })
}

export function createPurchaseDirectDeliveryVirtualOutbound(id, data) {
  return request({
    url: '/purchase/direct-delivery/' + id + '/virtual-outbound',
    method: 'post',
    data
  })
}

export function cancelPurchaseDirectDelivery(id) {
  return request({
    url: '/purchase/direct-delivery/' + id + '/cancel',
    method: 'put'
  })
}
