import request from '@/utils/request'

export function listMaterialInbound(query) {
  return request({
    url: '/material/inbound/list',
    method: 'get',
    params: query
  })
}

export function getMaterialInbound(id) {
  return request({
    url: '/material/inbound/' + id,
    method: 'get'
  })
}

export function addMaterialInbound(data) {
  return request({
    url: '/material/inbound',
    method: 'post',
    data: data
  })
}

export function updateMaterialInbound(data) {
  return request({
    url: '/material/inbound',
    method: 'put',
    data: data
  })
}

export function confirmMaterialInbound(id) {
  return request({
    url: '/material/inbound/' + id + '/confirm',
    method: 'put'
  })
}

export function getSupplierReturnSummary(inboundId) {
  return request({
    url: '/purchase/supplier-return/inbound/' + inboundId + '/summary',
    method: 'get'
  })
}

export function createSupplierReturn(inboundId, data) {
  return request({
    url: '/purchase/supplier-return/inbound/' + inboundId,
    method: 'post',
    data
  })
}

export function delMaterialInbound(id) {
  return request({
    url: '/material/inbound/' + id,
    method: 'delete'
  })
}
