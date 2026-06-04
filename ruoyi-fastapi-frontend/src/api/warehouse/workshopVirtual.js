import request from '@/utils/request'

export function listWorkshopVirtualInventory(query) {
  return request({
    url: '/api/workshop/virtual-library/list',
    method: 'get',
    params: query
  })
}

export function listWorkshopVirtualFlow(query) {
  return request({
    url: '/api/workshop/virtual-library/flow/list',
    method: 'get',
    params: query
  })
}
