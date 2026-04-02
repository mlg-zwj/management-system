import request from '@/utils/request'

export function listAssembly(query) {
  return request({
    url: '/system/assembly/list',
    method: 'get',
    params: query
  })
}

export function getAssembly(id) {
  return request({
    url: '/system/assembly/' + id,
    method: 'get'
  })
}

export function addAssembly(data) {
  return request({
    url: '/system/assembly',
    method: 'post',
    data
  })
}

export function updateAssembly(data) {
  return request({
    url: '/system/assembly',
    method: 'put',
    data
  })
}

export function delAssembly(ids) {
  return request({
    url: '/system/assembly/' + ids,
    method: 'delete'
  })
}

export function startAssembly(id, data = {}) {
  return request({
    url: '/system/assembly/' + id + '/start',
    method: 'put',
    data
  })
}

export function completeAssembly(id, data = {}) {
  return request({
    url: '/system/assembly/' + id + '/complete',
    method: 'put',
    data
  })
}

export function cancelAssembly(id, data = {}) {
  return request({
    url: '/system/assembly/' + id + '/cancel',
    method: 'put',
    data
  })
}
