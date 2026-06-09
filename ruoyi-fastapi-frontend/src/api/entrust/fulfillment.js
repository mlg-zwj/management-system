import request from '@/utils/request'

export function getFulfillmentDashboard() {
  return request({ url: '/entrust/fulfillment/dashboard', method: 'get' })
}

export function listFulfillmentOrders(stage) {
  return request({ url: '/entrust/fulfillment/orders', method: 'get', params: { stage } })
}

export function getOrderParts(orderId) {
  return request({ url: `/entrust/fulfillment/order/${orderId}/parts`, method: 'get' })
}

export function createMaterialShipment(data) {
  return request({ url: '/entrust/fulfillment/material-shipment', method: 'post', data })
}

export function listMaterialShipments(orderId) {
  return request({ url: '/entrust/fulfillment/material-shipment/list', method: 'get', params: { order_id: orderId } })
}

export function confirmMaterialReceipt(shipmentId, data) {
  return request({
    url: `/entrust/fulfillment/material-shipment/${shipmentId}/confirm-receipt`,
    method: 'post',
    data,
  })
}

export function createProductShipment(data) {
  return request({ url: '/entrust/fulfillment/product-shipment', method: 'post', data })
}

export function listProductShipments(orderId) {
  return request({ url: '/entrust/fulfillment/product-shipment/list', method: 'get', params: { order_id: orderId } })
}

export function confirmProductReceipt(shipmentId, data) {
  return request({
    url: `/entrust/fulfillment/product-shipment/${shipmentId}/confirm-receipt`,
    method: 'post',
    data,
  })
}

export function forceOrderStage(orderId, stage) {
  return request({ url: `/entrust/fulfillment/order/${orderId}/stage`, method: 'put', data: { stage } })
}

export function getCancelInfo(orderId) {
  return request({ url: `/entrust/fulfillment/order/${orderId}/cancel-info`, method: 'get' })
}

export function cancelEntrustOrder(orderId, data) {
  return request({ url: `/entrust/fulfillment/order/${orderId}/cancel`, method: 'post', data })
}

export function confirmReturnReceived(orderId) {
  return request({ url: `/entrust/fulfillment/order/${orderId}/confirm-return`, method: 'post' })
}
