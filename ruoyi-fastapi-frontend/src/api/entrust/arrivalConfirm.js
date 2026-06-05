import request from '@/utils/request'

export function listEntrustArrivalConfirm(query) {
  return request({
    url: '/entrust/arrival-confirm/list',
    method: 'get',
    params: query
  })
}

export function listEntrustArrivalSuppliers() {
  return request({
    url: '/entrust/arrival-confirm/suppliers',
    method: 'get'
  })
}

export function getEntrustArrivalConfirmDetail(shipmentId) {
  return request({
    url: '/entrust/arrival-confirm/' + shipmentId,
    method: 'get'
  })
}

export function confirmEntrustArrival(shipmentId, data) {
  return request({
    url: '/entrust/arrival-confirm/' + shipmentId + '/confirm',
    method: 'post',
    data
  })
}

export function confirmEntrustInbound(shipmentId, data) {
  return request({
    url: '/entrust/arrival-confirm/' + shipmentId + '/confirm-inbound',
    method: 'post',
    data
  })
}

export function listEntrustPendingInbound(query) {
  return request({
    url: '/entrust/arrival-confirm/inbound-pending',
    method: 'get',
    params: query
  })
}

export function getEntrustPendingInboundLines(shipmentId) {
  return request({
    url: '/entrust/arrival-confirm/inbound-pending/' + shipmentId + '/lines',
    method: 'get'
  })
}
