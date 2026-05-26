import request from '@/utils/request'

export function listPartInventory(query) {
  return request({
    url: '/system/partInventory/list',
    method: 'get',
    params: query
  })
}

export function getPartInventory(id) {
  return request({
    url: '/system/partInventory/' + id,
    method: 'get'
  })
}

export function addPartInventory(data) {
  return request({
    url: '/system/partInventory',
    method: 'post',
    data: data
  })
}

export function updatePartInventory(data) {
  return request({
    url: '/system/partInventory',
    method: 'put',
    data: data
  })
}

export function delPartInventory(id) {
  return request({
    url: '/system/partInventory/' + id,
    method: 'delete'
  })
}
