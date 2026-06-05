import request from '@/utils/request'

export function listPartInventory(query) {
  return request({
    url: '/system/partInventory/list',
    method: 'get',
    params: query
  })
}

export function getPartInventory(id) {
  return request({
    url: '/system/partInventory/' + id,
    method: 'get'
  })
}

export function addPartInventory(data) {
  return request({
    url: '/system/partInventory',
    method: 'post',
    data: data
  })
}

export function updatePartInventory(data) {
  return request({
    url: '/system/partInventory',
    method: 'put',
    data: data
  })
}

export function delPartInventory(id) {
  return request({
    url: '/system/partInventory/' + id,
    method: 'delete'
  })
}

export function outsourceStartTransfer(data) {
  return request({
    url: '/warehouse/partInventory/semi-finished/outsource-start',
    method: 'post',
    data: data
  })
}

export function createOutsourceOutboundTask(data) {
  return request({
    url: '/warehouse/partInventory/outsource/outbound-task',
    method: 'post',
    data: data
  })
}

export function outsourceCompleteInbound(data) {
  return request({
    url: '/warehouse/partInventory/outsource/complete-inbound',
    method: 'post',
    data: data
  })
}

export function semiFinishedStartProduction(data) {
  return request({
    url: '/warehouse/partInventory/semi-finished/start-production',
    method: 'post',
    data: data
  })
}

export function createSemiFinishedOutbound(data) {
  return request({
    url: '/warehouse/partInventory/semi-finished/outbound',
    method: 'post',
    data: data
  })
}

export function listSemiFinishedOutbound(query) {
  return request({
    url: '/warehouse/partInventory/semi-finished/outbound/list',
    method: 'get',
    params: query
  })
}

export function getSemiFinishedOutbound(id) {
  return request({
    url: '/warehouse/partInventory/semi-finished/outbound/' + id,
    method: 'get'
  })
}

export function confirmSemiFinishedOutbound(id) {
  return request({
    url: '/warehouse/partInventory/semi-finished/outbound/' + id + '/confirm',
    method: 'post'
  })
}

export function retrySemiFinishedOutboundCallback(id) {
  return request({
    url: '/warehouse/partInventory/semi-finished/outbound/' + id + '/callback-retry',
    method: 'post'
  })
}

export function retryPartInventoryFlowCallback(flowId) {
  return request({
    url: '/warehouse/partInventory/callback/flow/' + flowId + '/retry',
    method: 'post'
  })
}
