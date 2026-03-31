import request from '@/utils/request'

export function listMaterialCheckRecord(query) {
  return request({
    url: '/material/check/record/list',
    method: 'get',
    params: query
  })
}

export function listMaterialCheckDetail(query) {
  return request({
    url: '/material/check/detail/list',
    method: 'get',
    params: query
  })
}

export function executeMaterialCheck(moldId) {
  return request({
    url: '/material/check/execute/' + moldId,
    method: 'post'
  })
}

export function delMaterialCheckRecord(recordIds) {
  return request({
    url: '/material/check/' + recordIds,
    method: 'delete'
  })
}
