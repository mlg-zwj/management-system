import request from '@/utils/request'

export function listPurchaseApprovalTodo(query) {
  return request({
    url: '/purchase/approval/todo/list',
    method: 'get',
    params: query
  })
}

export function getPurchaseApprovalTaskDetail(taskId) {
  return request({
    url: '/purchase/approval/task/' + taskId,
    method: 'get'
  })
}

export function getPurchaseApprovalRequestDetail(requestId) {
  return request({
    url: '/purchase/approval/request/' + requestId,
    method: 'get'
  })
}

export function approvePurchaseApprovalTask(data) {
  return request({
    url: '/purchase/approval/approve',
    method: 'post',
    data
  })
}

export function rejectPurchaseApprovalTask(data) {
  return request({
    url: '/purchase/approval/reject',
    method: 'post',
    data
  })
}
