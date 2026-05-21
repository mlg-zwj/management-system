import request from '@/utils/request'

export function listSplitRule(query) {
  return request({
    url: '/master/split-rule/list',
    method: 'get',
    params: query
  })
}

export function getSplitRule(id) {
  return request({
    url: '/master/split-rule/' + id,
    method: 'get'
  })
}

export function addSplitRule(data) {
  return request({
    url: '/master/split-rule',
    method: 'post',
    data
  })
}

export function updateSplitRule(data) {
  return request({
    url: '/master/split-rule',
    method: 'put',
    data
  })
}

export function delSplitRule(ids) {
  return request({
    url: '/master/split-rule/' + ids,
    method: 'delete'
  })
}

export function toggleSplitRule(id, status) {
  return request({
    url: '/master/split-rule/' + id + '/toggle/' + status,
    method: 'put'
  })
}
