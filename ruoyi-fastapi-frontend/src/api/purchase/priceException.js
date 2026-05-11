import request from '@/utils/request'

export function listPriceException() {
  return request({
    url: '/purchase/price-exception/list',
    method: 'get'
  })
}
