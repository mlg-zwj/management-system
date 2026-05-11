import request from '@/utils/request'

export function listSteelPrice(query) {
  return request({
    url: '/master/steel-price/list',
    method: 'get',
    params: query
  })
}

export function getSteelPrice(id) {
  return request({
    url: '/master/steel-price/' + id,
    method: 'get'
  })
}

export function addSteelPrice(data) {
  return request({
    url: '/master/steel-price',
    method: 'post',
    data
  })
}

export function updateSteelPrice(data) {
  return request({
    url: '/master/steel-price',
    method: 'put',
    data
  })
}

export function delSteelPrice(ids) {
  return request({
    url: '/master/steel-price/' + ids,
    method: 'delete'
  })
}
