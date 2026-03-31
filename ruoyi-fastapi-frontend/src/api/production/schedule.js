import request from '@/utils/request'

export function listProductionSchedule(query) {
  return request({
    url: '/system/productionSchedule/list',
    method: 'get',
    params: query
  })
}

export function getProductionSchedule(id) {
  return request({
    url: '/system/productionSchedule/' + id,
    method: 'get'
  })
}

export function addProductionSchedule(data) {
  return request({
    url: '/system/productionSchedule',
    method: 'post',
    data: data
  })
}

export function updateProductionSchedule(data) {
  return request({
    url: '/system/productionSchedule',
    method: 'put',
    data: data
  })
}

export function delProductionSchedule(ids) {
  return request({
    url: '/system/productionSchedule/' + ids,
    method: 'delete'
  })
}

export function confirmProductionSchedule(id) {
  return request({
    url: '/system/productionSchedule/' + id + '/confirm',
    method: 'put'
  })
}

export function cancelProductionSchedule(id) {
  return request({
    url: '/system/productionSchedule/' + id + '/cancel',
    method: 'put'
  })
}

export function getAvailableMolds() {
  return request({
    url: '/system/productionSchedule/molds/available',
    method: 'get'
  })
}

export function getScheduleDetails(scheduleId) {
  return request({
    url: '/system/productionSchedule/' + scheduleId + '/details',
    method: 'get'
  })
}

export function addScheduleDetail(data) {
  return request({
    url: '/system/productionSchedule/details',
    method: 'post',
    data: data
  })
}

export function batchAddScheduleDetails(data) {
  return request({
    url: '/system/productionSchedule/details/batch',
    method: 'post',
    data: data
  })
}

export function updateScheduleDetail(data) {
  return request({
    url: '/system/productionSchedule/details',
    method: 'put',
    data: data
  })
}

export function delScheduleDetail(ids) {
  return request({
    url: '/system/productionSchedule/details/' + ids,
    method: 'delete'
  })
}

export function startProduction(detailId) {
  return request({
    url: '/system/productionSchedule/details/' + detailId + '/start',
    method: 'put'
  })
}

export function completeProduction(detailId) {
  return request({
    url: '/system/productionSchedule/details/' + detailId + '/complete',
    method: 'put'
  })
}

export function autoSchedule(data) {
  return request({
    url: '/system/productionSchedule/algorithm/auto',
    method: 'post',
    data: data
  })
}

export function backwardSchedule(data) {
  return request({
    url: '/system/productionSchedule/algorithm/backward',
    method: 'post',
    data: data
  })
}

export function generateGantt(data) {
  return request({
    url: '/system/productionSchedule/algorithm/gantt',
    method: 'post',
    data: data
  })
}
