import request from '@/utils/request'

export function listPriceCompare() {
  return request({
    url: '/purchase/price-compare/list',
    method: 'get'
  })
}

export function submitNegotiatedPriceApproval(data) {
  return request({
    url: '/purchase/price-compare/negotiated-approval',
    method: 'post',
    data
  })
}
