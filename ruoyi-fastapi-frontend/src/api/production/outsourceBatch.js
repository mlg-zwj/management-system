import request from '@/utils/request'
import { download } from '@/utils/request'

export function listOutsourceBatch(query) {
  return request({
    url: '/system/outsourceBatch/list',
    method: 'get',
    params: query
  })
}

export function getOutsourceBatch(batchId) {
  return request({
    url: '/system/outsourceBatch/' + batchId,
    method: 'get'
  })
}

export function addOutsourceBatch(data) {
  return request({
    url: '/system/outsourceBatch',
    method: 'post',
    data: data
  })
}

export function updateOutsourceBatch(data) {
  return request({
    url: '/system/outsourceBatch',
    method: 'put',
    data: data
  })
}

export function delOutsourceBatch(batchIds) {
  return request({
    url: '/system/outsourceBatch/' + batchIds,
    method: 'delete'
  })
}

export function listOutsourceBatchItems(batchId, query) {
  return request({
    url: '/system/outsourceBatch/' + batchId + '/items',
    method: 'get',
    params: query
  })
}

export function addOutsourceBatchItems(batchId, data) {
  return request({
    url: '/system/outsourceBatch/' + batchId + '/items',
    method: 'post',
    data: data
  })
}

export function delOutsourceBatchItems(itemIds) {
  return request({
    url: '/system/outsourceBatch/items/' + itemIds,
    method: 'delete'
  })
}

export function exportOutsourceBatch(batchId, filename, params = {}) {
  return download('/system/outsourceBatch/' + batchId + '/export', params, filename)
}

export function sendOutsourceBatch(batchId) {
  return request({
    url: '/system/outsourceBatch/send/' + batchId,
    method: 'post'
  })
}

export function completeOutsourceBatch(batchId) {
  return request({
    url: '/system/outsourceBatch/complete/' + batchId,
    method: 'post'
  })
}

export function cancelOutsourceBatch(batchId) {
  return request({
    url: '/system/outsourceBatch/cancel/' + batchId,
    method: 'post'
  })
}
