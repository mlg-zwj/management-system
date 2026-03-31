import request from '@/utils/request'

export function listPartCheckRecord(query) {
  return request({
    url: '/part/check/record/list',
    method: 'get',
    params: query
  })
}

export function listPartCheckDetail(query) {
  return request({
    url: '/part/check/detail/list',
    method: 'get',
    params: query
  })
}

export function executePartCheck(moldId) {
  return request({
    url: '/part/check/execute/' + moldId,
    method: 'post'
  })
}

export function delPartCheckRecord(recordIds) {
  return request({
    url: '/part/check/' + recordIds,
    method: 'delete'
  })
}
