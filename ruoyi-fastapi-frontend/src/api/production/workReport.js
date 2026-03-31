import request from '@/utils/request'

export function listWorkReport(query) {
  return request({
    url: '/production/workReport/list',
    method: 'get',
    params: query
  })
}

export function getWorkReport(id) {
  return request({
    url: '/production/workReport/' + id,
    method: 'get'
  })
}

export function addWorkReport(data) {
  return request({
    url: '/production/workReport',
    method: 'post',
    data: data
  })
}

export function delWorkReport(id) {
  return request({
    url: '/production/workReport/' + id,
    method: 'delete'
  })
}
