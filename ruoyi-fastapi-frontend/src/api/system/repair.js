import request from '@/utils/request'

export function listRepair(query) {
  return request({
    url: '/system/repair/list',
    method: 'get',
    params: query
  })
}

export function getRepairSummary(query) {
  return request({
    url: '/system/repair/summary',
    method: 'get',
    params: query
  })
}

export function getRepair(repairId) {
  return request({
    url: '/system/repair/' + repairId,
    method: 'get'
  })
}

export function getRepairFlow(repairId) {
  return request({
    url: '/system/repair/' + repairId + '/flow',
    method: 'get'
  })
}

export function previewRepairAttachment(resource) {
  return request({
    url: '/system/repair/attachment/preview',
    method: 'get',
    params: { resource }
  })
}

export function addRepair(data) {
  return request({
    url: '/system/repair',
    method: 'post',
    data: data
  })
}

export function updateRepair(data) {
  return request({
    url: '/system/repair',
    method: 'put',
    data: data
  })
}

export function delRepair(repairId) {
  return request({
    url: '/system/repair/' + repairId,
    method: 'delete'
  })
}

export function submitRepair(repairId, data = {}) {
  return request({
    url: '/system/repair/' + repairId + '/submit',
    method: 'post',
    data
  })
}

export function approveRepair(repairId, data) {
  return request({
    url: '/system/repair/' + repairId + '/approve',
    method: 'post',
    data
  })
}

export function submitRepairPlan(repairId, data) {
  return request({
    url: '/system/repair/' + repairId + '/plan',
    method: 'post',
    data
  })
}

export function reviewRepairPlan(repairId, data) {
  return request({
    url: '/system/repair/' + repairId + '/plan/review',
    method: 'post',
    data
  })
}

export function addRepairProgress(repairId, data) {
  return request({
    url: '/system/repair/' + repairId + '/progress',
    method: 'post',
    data
  })
}

export function submitRepairAcceptance(repairId, data = {}) {
  return request({
    url: '/system/repair/' + repairId + '/acceptance/submit',
    method: 'post',
    data
  })
}

export function reviewRepairAcceptance(repairId, data) {
  return request({
    url: '/system/repair/' + repairId + '/acceptance/review',
    method: 'post',
    data
  })
}

export function completeRepair(repairId, data = {}) {
  return request({
    url: '/system/repair/' + repairId + '/complete',
    method: 'post',
    data
  })
}

export function closeRepair(repairId, data) {
  return request({
    url: '/system/repair/' + repairId + '/close',
    method: 'post',
    data
  })
}
