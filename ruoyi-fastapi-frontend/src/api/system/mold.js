import request from '@/utils/request'

// 查询模具列表
export function listMold(query) {
  return request({
    url: '/system/mold/list',
    method: 'get',
    params: query
  })
}

// 查询模具详细
export function getMold(moldId) {
  return request({
    url: '/system/mold/' + moldId,
    method: 'get'
  })
}

// 新增模具
export function addMold(data) {
  return request({
    url: '/system/mold',
    method: 'post',
    data: data
  })
}

// 修改模具
export function updateMold(data) {
  return request({
    url: '/system/mold',
    method: 'put',
    data: data
  })
}

// 删除模具
export function delMold(moldId) {
  return request({
    url: '/system/mold/' + moldId,
    method: 'delete'
  })
}

// 模具ZIP批次导入
export function importMoldZip(file, projectId) {
  const formData = new FormData()
  formData.append('file', file)
  if (projectId !== undefined && projectId !== null && projectId !== '') {
    formData.append('project_id', projectId)
  }
  return request({
    url: '/system/mold/import-zip',
    method: 'post',
    data: formData,
    timeout: 10 * 60 * 1000,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

// 查询模具导入任务进度
export function getMoldImportTask(taskId) {
  return request({
    url: '/system/mold/import-task/' + taskId,
    method: 'get'
  })
}

// 发起整套模具委外
export function launchMoldOutsource(moldId) {
  return request({
    url: '/system/mold/' + moldId + '/launch-mold-outsource',
    method: 'post'
  })
}

// 发起模具重校验
export function recheckMold(moldId) {
  return request({
    url: '/system/mold/' + moldId + '/recheck',
    method: 'post'
  })
}

// 重试模具导入任务
export function retryMoldImportTask(taskId) {
  return request({
    url: '/system/mold/import-task/' + taskId + '/retry',
    method: 'post'
  })
}

// 查询模具金额信息
export function getMoldAmount(moldId) {
  return request({
    url: '/system/mold/amount/' + moldId,
    method: 'get'
  })
}

// 查询模具金额列表
export function listMoldAmountByMoldId(moldId) {
  return request({
    url: '/system/mold/amount/list/mold/' + moldId,
    method: 'get'
  })
}

// 查询项目下模具金额列表
export function listMoldAmount(projectId) {
  return request({
    url: '/system/mold/amount/list/' + projectId,
    method: 'get'
  })
}

// 新增模具金额
export function addMoldAmount(data) {
  return request({
    url: '/system/mold/amount',
    method: 'post',
    data: data
  })
}

// 修改模具金额
export function updateMoldAmount(data) {
  return request({
    url: '/system/mold/amount',
    method: 'put',
    data: data
  })
}

// 删除模具金额
export function delMoldAmount(amountId) {
  return request({
    url: '/system/mold/amount/' + amountId,
    method: 'delete'
  })
}
