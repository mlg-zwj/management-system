import request from '@/utils/request'

export function listPriceCompare() {
  return request({
    url: '/purchase/price-compare/list',
    method: 'get'
  })
}

export function submitNegotiatedPriceApproval(data) {
  return request({
    url: '/purchase/price-compare/negotiated-approval',
    method: 'post',
    data
  })
}

export function getPriceApprovalTodo(todoId) {
  return request({
    url: `/purchase/price-approval/todo/${todoId}`,
    method: 'get'
  })
}

export function approvePriceApprovalTodo(todoId, data) {
  return request({
    url: `/purchase/price-approval/todo/${todoId}/approve`,
    method: 'post',
    data
  })
}

export function rejectPriceApprovalTodo(todoId, data) {
  return request({
    url: `/purchase/price-approval/todo/${todoId}/reject`,
    method: 'post',
    data
  })
}
