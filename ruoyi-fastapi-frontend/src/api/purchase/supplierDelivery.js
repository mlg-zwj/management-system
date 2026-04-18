import request from '@/utils/request'

export function listPurchaseSupplierDelivery(query) {
  return request({
    url: '/purchase/supplier-delivery/list',
    method: 'get',
    params: query
  })
}

export function getPurchaseSupplierDelivery(id) {
  return request({
    url: '/purchase/supplier-delivery/' + id,
    method: 'get'
  })
}

export function createInboundFromSupplierDelivery(id) {
  return request({
    url: '/purchase/supplier-delivery/' + id + '/inbound',
    method: 'post'
  })
}

export function cancelPurchaseSupplierDelivery(id) {
  return request({
    url: '/purchase/supplier-delivery/' + id + '/cancel',
    method: 'put'
  })
}

export function delPurchaseSupplierDelivery(id) {
  return request({
    url: '/purchase/supplier-delivery/' + id,
    method: 'delete'
  })
}
