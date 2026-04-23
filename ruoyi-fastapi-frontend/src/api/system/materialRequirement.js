import request from '@/utils/request'

export function listMaterialRequirement(query) {
  return request({
    url: '/system/materialRequirement/list',
    method: 'get',
    params: query
  })
}

export function listMaterialRequirementByMold(moldId) {
  return request({
    url: '/system/materialRequirement/mold/' + moldId,
    method: 'get'
  })
}

export function getMaterialRequirement(id) {
  return request({
    url: '/system/materialRequirement/' + id,
    method: 'get'
  })
}

export function addMaterialRequirement(data) {
  return request({
    url: '/system/materialRequirement',
    method: 'post',
    data: data
  })
}

export function updateMaterialRequirement(data) {
  return request({
    url: '/system/materialRequirement',
    method: 'put',
    data: data
  })
}

export function delMaterialRequirement(id) {
  return request({
    url: '/system/materialRequirement/' + id,
    method: 'delete'
  })
}

export function syncMaterialRequirementByMold(moldId) {
  return request({
    url: '/system/materialRequirement/sync/mold/' + moldId,
    method: 'post'
  })
}
