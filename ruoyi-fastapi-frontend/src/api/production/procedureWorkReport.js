import request from '@/utils/request'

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
