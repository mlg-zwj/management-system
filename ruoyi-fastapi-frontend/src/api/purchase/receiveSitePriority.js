import request from '@/utils/request'

export function listReceiveSitePriority(query) {
  return request({
    url: '/purchase/receiveSitePriority/list',
    method: 'get',
    params: query
  })
}

export function addReceiveSitePriority(data) {
  return request({
    url: '/purchase/receiveSitePriority',
    method: 'post',
    data
  })
}

export function updateReceiveSitePriority(data) {
  return request({
    url: '/purchase/receiveSitePriority',
    method: 'put',
    data
  })
}
