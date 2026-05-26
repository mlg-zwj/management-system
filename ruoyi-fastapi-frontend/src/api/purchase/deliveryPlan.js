import request from '@/utils/request'

export function listPurchaseDeliveryPlan(query) {
  return request({
    url: '/purchase/delivery-plan/list',
    method: 'get',
    params: query
  })
}

export function splitPurchaseDeliveryPlan(data) {
  return request({
    url: '/purchase/delivery-plan/split',
    method: 'post',
    data
  })
}

export function processorReceiptPurchaseDeliveryPlan(data) {
  return request({
    url: '/purchase/delivery-plan/processor-receipt',
    method: 'post',
    data
  })
}

export function companyConfirmPurchaseDeliveryPlan(data) {
  return request({
    url: '/purchase/delivery-plan/company-confirm',
    method: 'post',
    data
  })
}
