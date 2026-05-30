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
    data
  })
}

export function updatePartner(data) {
  return request({
    url: '/system/partner',
    method: 'put',
    data
  })
}

export function delPartner(partnerId) {
  return request({
    url: '/system/partner/' + partnerId,
    method: 'delete'
  })
}
