import request from '@/utils/request'

export function listProjectNode(query) {
  return request({
    url: '/system/projectNode/list',
    method: 'get',
    params: query
  })
}

export function getProjectNode(projectNodeId) {
  return request({
    url: '/system/projectNode/' + projectNodeId,
    method: 'get'
  })
}

export function getNodesByProjectId(projectId) {
  return request({
    url: '/system/projectNode/project/' + projectId,
    method: 'get'
  })
}

export function getProjectProgress(projectId) {
  return request({
    url: '/system/projectNode/progress/' + projectId,
    method: 'get'
  })
}

export function addProjectNode(data) {
  return request({
    url: '/system/projectNode',
    method: 'post',
    data: data
  })
}

export function batchAddProjectNode(data) {
  return request({
    url: '/system/projectNode/batch',
    method: 'post',
    data: data
  })
}

export function updateProjectNode(data) {
  return request({
    url: '/system/projectNode',
    method: 'put',
    data: data
  })
}

export function updateNodeProgress(data) {
  return request({
    url: '/system/projectNode/progress',
    method: 'put',
    data: data
  })
}

export function delProjectNode(projectNodeIds) {
  return request({
    url: '/system/projectNode/' + projectNodeIds,
    method: 'delete'
  })
}
