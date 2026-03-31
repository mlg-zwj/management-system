import request from '@/utils/request'

export function listOutsourceOrder(query) {
  return request({
    url: '/system/outsourceOrder/list',
    method: 'get',
    params: query
  })
}

export function getOutsourceOrder(outsourceOrderId) {
  return request({
    url: '/system/outsourceOrder/' + outsourceOrderId,
    method: 'get'
  })
}

export function addOutsourceOrder(data) {
  return request({
    url: '/system/outsourceOrder',
    method: 'post',
    data: data
  })
}

export function updateOutsourceOrder(data) {
  return request({
    url: '/system/outsourceOrder',
    method: 'put',
    data: data
  })
}

export function delOutsourceOrder(outsourceOrderIds) {
  return request({
    url: '/system/outsourceOrder/' + outsourceOrderIds,
    method: 'delete'
  })
}

export function sendOutsourceOrder(outsourceOrderId) {
  return request({
    url: '/system/outsourceOrder/send/' + outsourceOrderId,
    method: 'post'
  })
}

export function completeOutsourceOrder(outsourceOrderId) {
  return request({
    url: '/system/outsourceOrder/complete/' + outsourceOrderId,
    method: 'post'
  })
}

export function cancelOutsourceOrder(outsourceOrderId) {
  return request({
    url: '/system/outsourceOrder/cancel/' + outsourceOrderId,
    method: 'post'
  })
}

export function getTrackingList(outsourceOrderId) {
  return request({
    url: '/system/outsourceOrder/tracking/' + outsourceOrderId,
    method: 'get'
  })
}

export function addTracking(data) {
  return request({
    url: '/system/outsourceOrder/tracking',
    method: 'post',
    data: data
  })
}
