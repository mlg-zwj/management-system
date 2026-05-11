import request from '@/utils/request'

export function listHardwarePrice(query) {
  return request({
    url: '/master/hardware-price/list',
    method: 'get',
    params: query
  })
}

export function getHardwarePrice(id) {
  return request({
    url: '/master/hardware-price/' + id,
    method: 'get'
  })
}

export function addHardwarePrice(data) {
  return request({
    url: '/master/hardware-price',
    method: 'post',
    data
  })
}

export function updateHardwarePrice(data) {
  return request({
    url: '/master/hardware-price',
    method: 'put',
    data
  })
}

export function delHardwarePrice(ids) {
  return request({
    url: '/master/hardware-price/' + ids,
    method: 'delete'
  })
}
