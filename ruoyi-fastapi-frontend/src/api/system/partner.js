import request from '@/utils/request'

export function listPartner(query) {
  return request({
    url: '/system/partner/list',
    method: 'get',
    params: query
  })
}

export function getPartner(partnerId) {
  return request({
    url: '/system/partner/' + partnerId,
    method: 'get'
  })
}

export function addPartner(data) {
  return request({
    url: '/system/partner',
    method: 'post',
    data: data
  })
}

export function updatePartner(data) {
  return request({
    url: '/system/partner',
    method: 'put',
    data: data
  })
}

export function delPartner(partnerId) {
  return request({
    url: '/system/partner/' + partnerId,
    method: 'delete'
  })
}
