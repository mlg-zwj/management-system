import request from '@/utils/request'

// 查询工艺列表
export function listProcess(query) {
  return request({
    url: '/system/process/list',
    method: 'get',
    params: query
  })
}

// 查询工艺详细
export function getProcess(processId) {
  return request({
    url: '/system/process/' + processId,
    method: 'get'
  })
}

// 新增工艺
export function addProcess(data) {
  return request({
    url: '/system/process',
    method: 'post',
    data: data
  })
}

// 修改工艺
export function updateProcess(data) {
  return request({
    url: '/system/process',
    method: 'put',
    data: data
  })
}

// 删除工艺
export function delProcess(processId) {
  return request({
    url: '/system/process/' + processId,
    method: 'delete'
  })
}

// 获取工艺关联的工序列表
export function getProcessOperations(processId) {
  return request({
    url: '/system/process/' + processId + '/operations',
    method: 'get'
  })
}

// 更新工艺关联的工序列表
export function updateProcessOperations(processId, data) {
  return request({
    url: '/system/process/' + processId + '/operations',
    method: 'put',
    data: data
  })
}

// 获取所有工艺编号（包括已删除的）
export function getAllProcessNumbers() {
  return request({
    url: '/system/process/numbers/all',
    method: 'get'
  })
}
