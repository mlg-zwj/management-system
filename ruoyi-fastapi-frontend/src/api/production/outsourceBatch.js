import request from '@/utils/request'

export function listOutsourceBatch(query) {
  return request({
    url: '/system/outsourceBatch/list',
    method: 'get',
    params: query
  })
}

export function listOutsourceBatchItems(batchId, query) {
  return request({
    url: '/system/outsourceBatch/' + batchId + '/items',
    method: 'get',
    params: query
  })
}
