import request from '@/utils/request'
import { download } from '@/utils/request'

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

// 导入工序价格基准
export function importOperation(file) {
  const formData = new FormData()
  formData.append('file', file)
  return request({
    url: '/system/operation/import',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

// 下载工序价格基准导入模板
export function downloadOperationImportTemplate(filename) {
  return download('/system/operation/importTemplate', {}, filename || '工序价格基准导入模板.xlsx')
}
