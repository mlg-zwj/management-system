import request from '@/utils/request'

export function listSupplierDelivery(query) {
  return request({
    url: '/supplier/delivery/list',
    method: 'get',
    params: query
  })
}

export function getSupplierDelivery(id) {
  return request({
    url: '/supplier/delivery/' + id,
    method: 'get'
  })
}

export function addSupplierDelivery(data) {
  return request({
    url: '/supplier/delivery',
    method: 'post',
    data
  })
}

export function cancelSupplierDelivery(id) {
  return request({
    url: '/supplier/delivery/' + id + '/cancel',
    method: 'put'
  })
}

export function listSupplierInbound(query) {
  return request({
    url: '/supplier/inbound/list',
    method: 'get',
    params: query
  })
}
