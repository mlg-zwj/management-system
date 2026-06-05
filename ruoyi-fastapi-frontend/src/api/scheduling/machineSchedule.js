import http from '@/api/scheduling'
import request from '@/utils/request'

export function fetchMachineSchedule(params) {
  return http.get('/scheduling/api/machine-schedule/', { params })
}

export function fetchMachineScheduleDetail(params) {
  return http.get('/scheduling/api/machine-schedule/detail/', { params })
}

export function moveMachineScheduleTask(payload) {
  return http.post('/scheduling/api/machine-schedule/move/', payload)
}

export function outsourceMachineScheduleTask(payload, config = {}) {
  return request({
    url: '/scheduling/api/machine-schedule/outsource/',
    method: 'post',
    data: payload,
    ...config,
  }).then((response) => ({ data: response }))
}

