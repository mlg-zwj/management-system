import request from '@/utils/request'

export function getProductionDashboardOverview(params) {
  return request({
    url: '/production/dashboard/overview',
    method: 'get',
    params
  })
}

export function getProductionDashboardBomOverview() {
  return request({
    url: '/production/dashboard/bom-overview',
    method: 'get'
  })
}
