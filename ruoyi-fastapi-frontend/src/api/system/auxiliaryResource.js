import request from '@/utils/request'

export function listAuxiliaryResource(query) {
  return request({
    url: '/system/auxiliary-resource/list',
    method: 'get',
    params: query
  })
}

export function getAuxiliaryResource(id) {
  return request({
    url: '/system/auxiliary-resource/' + id,
    method: 'get'
  })
}

export function addAuxiliaryResource(data) {
  return request({
    url: '/system/auxiliary-resource',
    method: 'post',
    data: data
  })
}

export function updateAuxiliaryResource(data) {
  return request({
    url: '/system/auxiliary-resource',
    method: 'put',
    data: data
  })
}

export function delAuxiliaryResource(id) {
  return request({
    url: '/system/auxiliary-resource/' + id,
    method: 'delete'
  })
}
