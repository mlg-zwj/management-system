import request from '@/utils/request'

export function listPurchaseDecisionGroups(query) {
  return request({
    url: '/purchase/decision/list',
    method: 'get',
    params: query
  })
}

export function getPurchaseDecisionDetail(groupId, params) {
  return request({
    url: '/purchase/decision/' + groupId,
    method: 'get',
    params
  })
}

export function confirmPurchaseDecision(groupId, data) {
  return request({
    url: '/purchase/decision/' + groupId + '/confirm',
    method: 'post',
    data
  })
}

export function submitHardwareQuoteApproval(groupId, data) {
  return request({
    url: '/purchase/decision/' + groupId + '/hardware-quote',
    method: 'post',
    data
  })
}

export function sendPurchaseDecisionInquiry(groupId, data) {
  return request({
    url: '/purchase/decision/' + groupId + '/send-inquiry',
    method: 'post',
    data
  })
}

export function sendPurchaseDecisionGroupInquiry(groupId, data) {
  return request({
    url: '/purchase/decision/' + groupId + '/inquiry',
    method: 'post',
    data
  })
}

export function createPurchaseDecisionOrder(groupId) {
  return request({
    url: '/purchase/decision/' + groupId + '/create-order',
    method: 'post'
  })
}
