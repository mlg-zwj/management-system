import request from '@/utils/request'

export function listPurchaseOrder(query) {
  return request({
    url: '/purchase/order/list',
    method: 'get',
    params: query
  })
}

export function getPurchaseOrder(id) {
  return request({
    url: '/purchase/order/' + id,
    method: 'get'
  })
}

export function getPurchaseOrderDetailList(orderId) {
  return request({
    url: '/purchase/order/detail/list/' + orderId,
    method: 'get'
  })
}

export function addPurchaseOrder(data) {
  return request({
    url: '/purchase/order',
    method: 'post',
    data: data
  })
}

export function updatePurchaseOrder(data) {
  return request({
    url: '/purchase/order',
    method: 'put',
    data: data
  })
}

export function confirmPurchaseOrder(id) {
  return request({
    url: '/purchase/order/' + id + '/confirm',
    method: 'put'
  })
}

export function delPurchaseOrder(id) {
  return request({
    url: '/purchase/order/' + id,
    method: 'delete'
  })
}

export function previewPurchaseOrderSplit(data) {
  return request({
    url: '/purchase/order/split/preview',
    method: 'post',
    data: data
  })
}

export function createPurchaseOrderSplit(data) {
  return request({
    url: '/purchase/order/split/create',
    method: 'post',
    data: data
  })
}
