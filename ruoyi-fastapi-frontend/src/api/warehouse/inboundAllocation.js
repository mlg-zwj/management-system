import request from '@/utils/request'

export function listInboundAllocation(query) {
  return request({
    url: '/inbound/allocation/list',
    method: 'get',
    params: query
  })
}

export function getInboundAllocation(id) {
  return request({
    url: '/inbound/allocation/' + id,
    method: 'get'
  })
}

export function getMaterialRequirements(materialId) {
  return request({
    url: '/inbound/allocation/requirements/' + materialId,
    method: 'get'
  })
}

export function allocateToMold(data) {
  return request({
    url: '/inbound/allocation/allocate',
    method: 'post',
    data: data
  })
}

export function delInboundAllocation(ids) {
  return request({
    url: '/inbound/allocation/' + ids,
    method: 'delete'
  })
}
