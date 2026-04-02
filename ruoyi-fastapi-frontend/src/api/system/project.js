import request from '@/utils/request'
import { download } from '@/utils/request'

// 查询项目列表
export function listProject(query) {
  return request({
    url: '/system/project/list',
    method: 'get',
    params: query
  })
}

// 查询项目详细
export function getProject(projectId) {
  return request({
    url: '/system/project/' + projectId,
    method: 'get'
  })
}

// 查询项目外部整套承接记录
export function getProjectOutsourcePackage(projectId) {
  return request({
    url: '/system/project/' + projectId + '/outsourcePackage',
    method: 'get'
  })
}

// 新增项目
export function addProject(data) {
  return request({
    url: '/system/project',
    method: 'post',
    data: data
  })
}

// 修改项目
export function updateProject(data) {
  return request({
    url: '/system/project',
    method: 'put',
    data: data
  })
}

// 保存项目外部整套承接记录
export function updateProjectOutsourcePackage(projectId, data) {
  return request({
    url: '/system/project/' + projectId + '/outsourcePackage',
    method: 'put',
    data: data
  })
}

export function getProjectOutsourcePackageTrace(projectId) {
  return request({
    url: '/system/project/' + projectId + '/outsourcePackage/trace',
    method: 'get'
  })
}

export function getProjectDesignChanges(projectId) {
  return request({
    url: '/system/project/' + projectId + '/designChanges',
    method: 'get'
  })
}

export function addProjectDesignChange(projectId, data) {
  return request({
    url: '/system/project/' + projectId + '/designChanges',
    method: 'post',
    data: data
  })
}

export function submitProjectDesignChange(designChangeId) {
  return request({
    url: '/system/project/designChanges/' + designChangeId + '/submit',
    method: 'post'
  })
}

export function reviewProjectDesignChange(data) {
  return request({
    url: '/system/project/designChanges/review',
    method: 'post',
    data: data
  })
}

export function confirmProjectDesignChange(data) {
  return request({
    url: '/system/project/designChanges/confirm',
    method: 'post',
    data: data
  })
}

export function getProjectDelayAgreements(projectId) {
  return request({
    url: '/system/project/' + projectId + '/delayAgreements',
    method: 'get'
  })
}

export function getProjectQualityAgreements(projectId) {
  return request({
    url: '/system/project/' + projectId + '/qualityAgreements',
    method: 'get'
  })
}

export function addProjectDelayAgreement(projectId, data) {
  return request({
    url: '/system/project/' + projectId + '/delayAgreements',
    method: 'post',
    data: data
  })
}

export function updateProjectDelayAgreement(projectId, data) {
  return request({
    url: '/system/project/' + projectId + '/delayAgreements',
    method: 'put',
    data: data
  })
}

export function addProjectQualityAgreement(projectId, data) {
  return request({
    url: '/system/project/' + projectId + '/qualityAgreements',
    method: 'post',
    data: data
  })
}

export function updateProjectQualityAgreement(projectId, data) {
  return request({
    url: '/system/project/' + projectId + '/qualityAgreements',
    method: 'put',
    data: data
  })
}

// 删除项目
export function delProject(projectId) {
  return request({
    url: '/system/project/' + projectId,
    method: 'delete'
  })
}

// 导出项目
export function exportProject(data, filename) {
  return download('/system/project/export', data, filename)
}

// 导入项目
export function importProject(file) {
  const formData = new FormData()
  formData.append('file', file)
  return request({
    url: '/system/project/import',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    timeout: 120000
  })
}
