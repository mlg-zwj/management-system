import request from '@/utils/request'

export function listWorkOrder(query) {
  return request({
    url: '/production/workOrder/list',
    method: 'get',
    params: query
  })
}

export function getWorkOrder(id) {
  return request({
    url: '/production/workOrder/' + id,
    method: 'get'
  })
}

export function addWorkOrder(data) {
  return request({
    url: '/production/workOrder',
    method: 'post',
    data: data
  })
}

export function updateWorkOrder(data) {
  return request({
    url: '/production/workOrder',
    method: 'put',
    data: data
  })
}

export function delWorkOrder(id) {
  return request({
    url: '/production/workOrder/' + id,
    method: 'delete'
  })
}
