import request from '@/utils/request'

export function getVisualScreenOverview(params) {
  return request({
    url: '/production/visual-screen/overview',
    method: 'get',
    params
  })
}

export function getVisualScreenRiskList(params) {
  return request({
    url: '/production/visual-screen/risk-list',
    method: 'get',
    params
  })
}
