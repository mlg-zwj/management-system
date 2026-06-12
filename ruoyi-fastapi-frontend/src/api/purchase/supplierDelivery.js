import request from '@/utils/request'

export function listPurchaseSupplierDelivery(query) {
  return request({
    url: '/purchase/supplier-delivery/list',
    method: 'get',
    params: query
  })
}

export function listPurchaseSupplierDeliveryModifiable(query) {
  return request({
    url: '/purchase/supplier-delivery/modifiable-list',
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

export function getPurchaseSupplierDeliveryModifyPreview(id) {
  return request({
    url: '/purchase/supplier-delivery/' + id + '/modify-preview',
    method: 'get'
  })
}

export function updatePurchaseSupplierDelivery(id, data) {
  return request({
    url: '/purchase/supplier-delivery/' + id,
    method: 'put',
    data
  })
}

export function createPurchaseSupplierDeliveryModifyRequest(id, data) {
  return request({
    url: '/purchase/supplier-delivery/' + id + '/modify-request',
    method: 'post',
    data
  })
}

export function listPurchaseSupplierDeliveryException(query) {
  return request({
    url: '/purchase/supplier-delivery/exception/list',
    method: 'get',
    params: query
  })
}

export function actionPurchaseSupplierDeliveryException(id, data) {
  return request({
    url: '/purchase/supplier-delivery/exception/' + id + '/action',
    method: 'put',
    data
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
