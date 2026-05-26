import request from '@/utils/request'

export function listPurchaseRequest(query) {
  return request({
    url: '/purchase/request/list',
    method: 'get',
    params: query
  })
}

export function getPurchaseRequest(id) {
  return request({
    url: '/purchase/request/' + id,
    method: 'get'
  })
}

export function listPurchaseRequestDetail(query) {
  return request({
    url: '/purchase/request/detail/list',
    method: 'get',
    params: query
  })
}

export function addPurchaseRequest(data) {
  return request({
    url: '/purchase/request',
    method: 'post',
    data: data
  })
}

export function updatePurchaseRequest(data) {
  return request({
    url: '/purchase/request',
    method: 'put',
    data: data
  })
}

export function delPurchaseRequest(id) {
  return request({
    url: '/purchase/request/' + id,
    method: 'delete'
  })
}

export function listMoldForPurchase(query) {
  return request({
    url: '/system/mold/list',
    method: 'get',
    params: query
  })
}

export function getMoldBomShortage(moldId, query) {
  return request({
    url: '/system/bom/shortage/' + moldId,
    method: 'get',
    params: query
  })
}

export function addPurchaseRequestDetail(data) {
  return request({
    url: '/purchase/request/detail',
    method: 'post',
    data: data
  })
}

export function delPurchaseRequestDetail(id) {
  return request({
    url: '/purchase/request/detail/' + id,
    method: 'delete'
  })
}

export function approvePurchaseRequest(id) {
  return request({
    url: '/purchase/request/approve/' + id,
    method: 'put'
  })
}

export function cancelPurchaseRequest(id) {
  return request({
    url: '/purchase/request/cancel/' + id,
    method: 'put'
  })
}

export function matchPurchaseRequestSuppliers(id) {
  return request({
    url: '/purchase/request/' + id + '/supplier-match',
    method: 'post'
  })
}

export function matchPurchaseRequestDetailSuppliers(id) {
  return request({
    url: '/purchase/request/detail/' + id + '/supplier-match',
    method: 'post'
  })
}

export function listPurchaseRequestDetailSupplierCandidates(id) {
  return request({
    url: '/purchase/request/detail/' + id + '/supplier-candidate/list',
    method: 'get'
  })
}

export function listPurchaseRequestDetailSupplierDecisions(id) {
  return request({
    url: '/purchase/request/detail/' + id + '/supplier-decision/list',
    method: 'get'
  })
}

export function confirmPurchaseRequestDetailSupplier(id, data) {
  return request({
    url: '/purchase/request/detail/' + id + '/supplier-decision/confirm',
    method: 'post',
    data
  })
}
