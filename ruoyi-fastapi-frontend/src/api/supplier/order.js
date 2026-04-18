import request from '@/utils/request'

export function listSupplierPurchaseOrder(query) {
  return request({
    url: '/supplier/purchase-order/list',
    method: 'get',
    params: query
  })
}

export function getSupplierPurchaseOrder(id) {
  return request({
    url: '/supplier/purchase-order/' + id,
    method: 'get'
  })
}

export function acceptSupplierPurchaseOrder(id, data) {
  return request({
    url: '/supplier/purchase-order/' + id + '/accept',
    method: 'put',
    data
  })
}

export function rejectSupplierPurchaseOrder(id, data) {
  return request({
    url: '/supplier/purchase-order/' + id + '/reject',
    method: 'put',
    data
  })
}

export function updateSupplierPurchaseOrderProgress(detailId, data) {
  return request({
    url: '/supplier/purchase-order/detail/' + detailId + '/progress',
    method: 'put',
    data
  })
}
