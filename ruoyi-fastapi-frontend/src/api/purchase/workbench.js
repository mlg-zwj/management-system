import request from '@/utils/request'

export function getPurchaseWorkbenchSummary() {
  return request({
    url: '/purchase/workbench/summary',
    method: 'get'
  })
}

export function listPurchaseWorkbenchOverviewRows() {
  return request({
    url: '/purchase/workbench/overview/list',
    method: 'get'
  })
}

export function getPurchaseWorkbenchNodeHistory(moldId, nodeCode) {
  return request({
    url: '/purchase/workbench/overview/history/' + moldId + '/' + nodeCode,
    method: 'get'
  })
}

export function listPurchaseWorkbenchSplitRows() {
  return request({
    url: '/purchase/workbench/split/list',
    method: 'get'
  })
}

export function getPurchaseWorkbenchSplitDetail(requestId) {
  return request({
    url: '/purchase/workbench/split/' + requestId,
    method: 'get'
  })
}

export function confirmPurchaseWorkbenchSplit(data) {
  return request({
    url: '/purchase/workbench/split/confirm',
    method: 'post',
    data
  })
}
