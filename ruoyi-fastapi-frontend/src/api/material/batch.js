import request from '@/utils/request'

export function listMaterialBatch(query) {
  return request({
    url: '/material/batch/list',
    method: 'get',
    params: query
  })
}

export function getMaterialBatch(id) {
  return request({
    url: '/material/batch/' + id,
    method: 'get'
  })
}

export function delMaterialBatch(id) {
  return request({
    url: '/material/batch/' + id,
    method: 'delete'
  })
}
