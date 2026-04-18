import request from '@/utils/request'

export function listScheduleTriggerEvent(query) {
  return request({
    url: '/schedule/triggerEvent/list',
    method: 'get',
    params: query
  })
}

export function getScheduleTriggerEvent(id) {
  return request({
    url: '/schedule/triggerEvent/' + id,
    method: 'get'
  })
}

export function handleScheduleTriggerEvent(id, data) {
  return request({
    url: '/schedule/triggerEvent/' + id + '/handle',
    method: 'put',
    data: data
  })
}

export function ignoreScheduleTriggerEvent(id, data) {
  return request({
    url: '/schedule/triggerEvent/' + id + '/ignore',
    method: 'put',
    data: data
  })
}
