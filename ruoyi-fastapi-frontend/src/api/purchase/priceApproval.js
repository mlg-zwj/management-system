import request from '@/utils/request'

export function listPriceApproval(query) {
  return request({
    url: '/purchase/price-approval/list',
    method: 'get',
    params: query
  })
}

export function getPriceApproval(id) {
  return request({
    url: '/purchase/price-approval/' + id,
    method: 'get'
  })
}

export function addPriceApproval(data) {
  return request({
    url: '/purchase/price-approval',
    method: 'post',
    data
  })
}

export function approvePriceApproval(id, data) {
  return request({
    url: '/purchase/price-approval/' + id + '/approve',
    method: 'post',
    data
  })
}

export function rejectPriceApproval(id, data) {
  return request({
    url: '/purchase/price-approval/' + id + '/reject',
    method: 'post',
    data
  })
}
