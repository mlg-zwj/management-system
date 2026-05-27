import request from '@/utils/request'

export function listWorkOrder(query) {
  return request({
    url: '/production/workOrder/list',
    method: 'get',
    params: query
  })
}

export function getWorkOrderOverview(params) {
  return request({
    url: '/production/workOrder/overview',
    method: 'get',
    params
  })
}

export function getWorkOrderBomOverview() {
  return request({
    url: '/production/workOrder/bom-overview',
    method: 'get'
  })
}

export function getWorkOrder(id) {
  return request({
    url: '/production/workOrder/' + id,
    method: 'get'
  })
}

export function getWorkOrderExecutionDetail(id) {
  return request({
    url: '/production/workOrder/' + id + '/execution-detail',
    method: 'get'
  })
}

export function getWorkOrderElectronicOrder(id) {
  return request({
    url: '/production/workOrder/' + id + '/electronic-order',
    method: 'get'
  })
}

export function getScanWorkOrderDetail(id) {
  return request({
    url: '/scan/work-order/' + id + '/detail',
    method: 'get',
    headers: { isToken: false }
  })
}

export function listScanFinishedWarehouses() {
  return request({
    url: '/scan/work-order/warehouses/finished',
    method: 'get',
    headers: { isToken: false }
  })
}

export function previewScanWorkOrderNcAttachment(id, fileName) {
  return request({
    url: '/scan/work-order/' + id + '/nc-program-attachments/preview',
    method: 'get',
    params: { fileName },
    headers: { isToken: false }
  })
}

export function getScanWorkOrderRepairFlow(workOrderId, repairOrderId) {
  return request({
    url: '/scan/work-order/' + workOrderId + '/repair/' + repairOrderId + '/flow',
    method: 'get',
    headers: { isToken: false }
  })
}

export function submitWorkOrderMaterialAction(data) {
  return request({
    url: '/production/workOrder/material-action',
    method: 'post',
    data
  })
}

export function archiveWorkOrder(data) {
  return request({
    url: '/production/workOrder/archive',
    method: 'post',
    data
  })
}

export function getWorkOrderWorkspaceFocusDetails(params) {
  return request({
    url: '/production/workOrder/workspace/focus-details',
    method: 'get',
    params
  })
}

export function addWorkOrder(data) {
  return request({
    url: '/production/workOrder',
    method: 'post',
    data: data
  })
}

export function updateWorkOrder(data) {
  return request({
    url: '/production/workOrder',
    method: 'put',
    data: data
  })
}

export function delWorkOrder(id) {
  return request({
    url: '/production/workOrder/' + id,
    method: 'delete'
  })
}

export function listWorkOrderCandidates(query) {
  return request({
    url: '/production/workOrder/candidates',
    method: 'get',
    params: query
  })
}

export function generateWorkOrder(data) {
  return request({
    url: '/production/workOrder/generate',
    method: 'post',
    data: data
  })
}

export function listPendingScheduleWorkOrder(query) {
  return request({
    url: '/production/workOrder/pending/list',
    method: 'get',
    params: query
  })
}

export function writebackSchedule(data) {
  return request({
    url: '/production/workOrder/schedule/writeback',
    method: 'post',
    data: data
  })
}

export function writebackScheduleFailure(data) {
  return request({
    url: '/production/workOrder/schedule/fail',
    method: 'post',
    data: data
  })
}

export function createRepairFromWorkOrder(data) {
  return request({
    url: '/production/workOrder/abnormal/repair',
    method: 'post',
    data: data
  })
}

export function analyzeWorkOrderDesignImpact(id) {
  return request({
    url: '/production/workOrder/' + id + '/design-impact',
    method: 'get'
  })
}

export function markWorkOrderDesignImpact(data) {
  return request({
    url: '/production/workOrder/design-impact/mark',
    method: 'post',
    data: data
  })
}

export function createReworkWorkOrder(data) {
  return request({
    url: '/production/workOrder/rework/create',
    method: 'post',
    data: data
  })
}

export function submitRescheduleRequest(data) {
  return request({
    url: '/production/workOrder/reschedule/request',
    method: 'post',
    data: data
  })
}

export function handleRescheduleRequest(data) {
  return request({
    url: '/production/workOrder/reschedule/handle',
    method: 'post',
    data: data
  })
}
