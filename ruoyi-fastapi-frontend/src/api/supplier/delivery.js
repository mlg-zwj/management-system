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

export function getSupplierDeliveryModifyRequest(id) {
  return request({
    url: '/supplier/delivery/modify-request/' + id,
    method: 'get'
  })
}

export function confirmSupplierDeliveryModifyRequest(id, data) {
  return request({
    url: '/supplier/delivery/modify-request/' + id + '/confirm',
    method: 'put',
    data
  })
}

export function rejectSupplierDeliveryModifyRequest(id, data) {
  return request({
    url: '/supplier/delivery/modify-request/' + id + '/reject',
    method: 'put',
    data
  })
}

export function updateSupplierDelivery(id, data) {
  return request({
    url: '/supplier/delivery/' + id,
    method: 'put',
    data
  })
}

export function listSupplierDeliveryAvailableDetails(query) {
  return request({
    url: '/supplier/delivery/available-details',
    method: 'get',
    params: query
  })
}

export function listSupplierDeliveryAvailableDestinations(query) {
  return request({
    url: '/supplier/delivery/available-destinations',
    method: 'get',
    params: query
  })
}

export function listSupplierDeliveryAvailablePlans(query) {
  return request({
    url: '/supplier/delivery/available-plans',
    method: 'get',
    params: query
  })
}

export function addSupplierDelivery(data) {
  return request({
    url: '/supplier/delivery',
    method: 'post',
    data
  })
}

export function listSupplierDeliveryException(query) {
  return request({
    url: '/supplier/delivery-exception/list',
    method: 'get',
    params: query
  })
}

export function cancelSupplierDelivery(id) {
  return request({
    url: '/supplier/delivery/' + id + '/cancel',
    method: 'put'
  })
}

export function deleteSupplierDelivery(id) {
  return request({
    url: '/supplier/delivery/' + id,
    method: 'delete'
  })
}

export function listSupplierInbound(query) {
  return request({
    url: '/supplier/inbound/list',
    method: 'get',
    params: query
  })
}
