import request from '@/utils/request'

// 查询工序列表
export function listOperation(query) {
  return request({
    url: '/system/operation/list',
    method: 'get',
    params: query
  })
}

// 查询工序详细
export function getOperation(operationId) {
  return request({
    url: '/system/operation/' + operationId,
    method: 'get'
  })
}

// 新增工序
export function addOperation(data) {
  return request({
    url: '/system/operation',
    method: 'post',
    data: data
  })
}

// 修改工序
export function updateOperation(data) {
  return request({
    url: '/system/operation',
    method: 'put',
    data: data
  })
}

// 删除工序
export function delOperation(operationId) {
  return request({
    url: '/system/operation/' + operationId,
    method: 'delete'
  })
}

