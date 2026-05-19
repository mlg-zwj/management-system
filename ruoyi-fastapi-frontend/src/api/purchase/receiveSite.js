import request from '@/utils/request'

export function listReceiveSite(query) {
  return request({
    url: '/purchase/receiveSite/list',
    method: 'get',
    params: query
  })
}

export function addReceiveSite(data) {
  return request({
    url: '/purchase/receiveSite',
    method: 'post',
    data
  })
}

export function updateReceiveSite(data) {
  return request({
    url: '/purchase/receiveSite',
    method: 'put',
    data
  })
}
