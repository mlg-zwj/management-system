import request from '@/utils/request'

export function getPurchaseWorkbenchSummary() {
  return request({
    url: '/purchase/workbench/summary',
    method: 'get'
  })
}
