import request from '@/utils/request'

export function getSupplierQueryByMold(query) {
  return request({
    url: '/supplier/query/by-mold',
    method: 'get',
    params: query
  })
}

export function submitSupplierException(data) {
  return request({
    url: '/supplier/exception',
    method: 'post',
    data
  })
}
