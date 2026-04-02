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

export function delMaterialInbound(id) {
  return request({
    url: '/material/inbound/' + id,
    method: 'delete'
  })
}
