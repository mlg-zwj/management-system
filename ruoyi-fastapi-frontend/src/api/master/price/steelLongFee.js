import request from '@/utils/request'

export function listSteelLongFee(query) {
  return request({
    url: '/master/steel-long-fee/list',
    method: 'get',
    params: query
  })
}

export function getSteelLongFee(id) {
  return request({
    url: '/master/steel-long-fee/' + id,
    method: 'get'
  })
}

export function addSteelLongFee(data) {
  return request({
    url: '/master/steel-long-fee',
    method: 'post',
    data
  })
}

export function updateSteelLongFee(data) {
  return request({
    url: '/master/steel-long-fee',
    method: 'put',
    data
  })
}

export function delSteelLongFee(ids) {
  return request({
    url: '/master/steel-long-fee/' + ids,
    method: 'delete'
  })
}
