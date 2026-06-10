import request from '@/utils/request'

export function listOutsourceOrder(query) {
  return request({
    url: '/system/outsourceOrder/list',
    method: 'get',
    params: query
  })
}
