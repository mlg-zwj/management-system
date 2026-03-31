import request from '@/utils/request'

export function listDeliveryChange(query) {
  return request({
    url: '/system/deliveryChange/list',
    method: 'get',
    params: query
  })
}

export function getDeliveryChange(id) {
  return request({
    url: '/system/deliveryChange/' + id,
    method: 'get'
  })
}

export function addDeliveryChange(data) {
  return request({
    url: '/system/deliveryChange',
    method: 'post',
    data: data
  })
}

export function updateDeliveryChange(data) {
  return request({
    url: '/system/deliveryChange',
    method: 'put',
    data: data
  })
}

export function delDeliveryChange(id) {
  return request({
    url: '/system/deliveryChange/' + id,
    method: 'delete'
  })
}

export function approveDeliveryChange(data) {
  return request({
    url: '/system/deliveryChange/approve',
    method: 'put',
    data: data
  })
}
