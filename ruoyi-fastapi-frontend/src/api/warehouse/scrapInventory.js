import request from '@/utils/request'

export function listScrapInventory(query) {
  return request({
    url: '/material/scrap/list',
    method: 'get',
    params: query
  })
}

export function getScrapInventory(id) {
  return request({
    url: '/material/scrap/' + id,
    method: 'get'
  })
}

export function addScrapInventory(data) {
  return request({
    url: '/material/scrap',
    method: 'post',
    data: data
  })
}

export function updateScrapInventory(id, data) {
  return request({
    url: '/material/scrap/' + id,
    method: 'put',
    data: data
  })
}

export function delScrapInventory(ids) {
  return request({
    url: '/material/scrap/' + ids,
    method: 'delete'
  })
}
