import request from '@/utils/request'
import schedulingHttp from '@/api/scheduling'

export function listProcedureWorkReport(query) {
  return request({
    url: '/production/procedureWorkReport/list',
    method: 'get',
    params: query
  })
}

export function getProcedureWorkReport(id) {
  return request({
    url: '/production/procedureWorkReport/' + id,
    method: 'get'
  })
}

export function listProcedureWorkReportOrders(query) {
  return request({
    url: '/production/procedureWorkReport/orders',
    method: 'get',
    params: query
  })
}

export function listDashboardOrders(query) {
  return request({
    url: '/scheduling/api/dashboard/orders/',
    method: 'get',
    params: query
  })
}

export function runDashboardOrderAction(data) {
  return request({
    url: '/scheduling/api/dashboard/order-action/',
    method: 'post',
    data
  }).then((response) => ({ data: response }))
}

export function outsourceDashboardOrder(data) {
  return schedulingHttp.post('/scheduling/api/machine-schedule/outsource/', data)
}

export function addProcedureWorkReport(data) {
  return request({
    url: '/production/procedureWorkReport',
    method: 'post',
    data
  })
}

export function delProcedureWorkReport(id) {
  return request({
    url: '/production/procedureWorkReport/' + id,
    method: 'delete'
  })
}
