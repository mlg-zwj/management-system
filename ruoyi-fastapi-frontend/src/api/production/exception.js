import request from '@/utils/request'

export function listProductionException(query) {
  return request({
    url: '/production/exception/list',
    method: 'get',
    params: query
  })
}

export function getProductionException(id) {
  return request({
    url: '/production/exception/' + id,
    method: 'get'
  })
}

export function addProductionException(data) {
  return request({
    url: '/production/exception',
    method: 'post',
    data
  })
}

export function updateProductionException(data) {
  return request({
    url: '/production/exception/update',
    method: 'post',
    data
  })
}

export function delProductionException(id) {
  return request({
    url: '/production/exception/' + id,
    method: 'delete'
  })
}

export function listExceptionCenter(query) {
  return request({
    url: '/production/exception/center/list',
    method: 'get',
    params: query
  })
}

export function getExceptionCenterDetail(id) {
  return request({
    url: '/production/exception/center/' + id,
    method: 'get'
  })
}

export function getPartState(query) {
  return request({
    url: '/production/exception/part-state/query',
    method: 'get',
    params: query
  })
}

export function getExceptionSourceLines(query) {
  return request({
    url: '/production/exception/source-lines',
    method: 'get',
    params: query
  })
}

export function listExceptionTrace(query) {
  return request({
    url: '/production/exception/trace/list',
    method: 'get',
    params: query
  })
}

export function createRepairOrderFromException(id, data) {
  return request({
    url: '/production/exception/' + id + '/create-repair-order',
    method: 'post',
    data
  })
}
