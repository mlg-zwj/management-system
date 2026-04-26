import request from '@/utils/request'
import { clearViewState, markViewStateDirty } from '@/utils/viewStateCache'

const WORK_ORDER_VIEW_CACHE_KEY = 'production:workOrder:index'

function invalidateWorkOrderViewCache() {
  clearViewState(WORK_ORDER_VIEW_CACHE_KEY)
  markViewStateDirty(WORK_ORDER_VIEW_CACHE_KEY)
}

export function listWorkReport(query) {
  return request({
    url: '/production/workReport/list',
    method: 'get',
    params: query
  })
}

export function getWorkReport(id) {
  return request({
    url: '/production/workReport/' + id,
    method: 'get'
  })
}

export function addWorkReport(data) {
  return request({
    url: '/production/workReport',
    method: 'post',
    data: data
  }).then((response) => {
    invalidateWorkOrderViewCache()
    return response
  })
}

export function delWorkReport(id) {
  return request({
    url: '/production/workReport/' + id,
    method: 'delete'
  }).then((response) => {
    invalidateWorkOrderViewCache()
    return response
  })
}
