import request from '@/utils/request'

export function listMaterialStockFlow(query) {
  return request({
    url: '/material/stock-flow/list',
    method: 'get',
    params: query
  })
}
