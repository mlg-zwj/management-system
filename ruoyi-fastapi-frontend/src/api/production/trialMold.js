import request from '@/utils/request'

export function listTrialMold(query) {
  return request({
    url: '/trialMold/list',
    method: 'get',
    params: query
  })
}

export function getTrialMold(id) {
  return request({
    url: '/trialMold/' + id,
    method: 'get'
  })
}

export function addTrialMold(data) {
  return request({
    url: '/trialMold',
    method: 'post',
    data: data
  })
}

export function updateTrialMold(data) {
  return request({
    url: '/trialMold',
    method: 'put',
    data: data
  })
}

export function delTrialMold(ids) {
  return request({
    url: '/trialMold/' + ids,
    method: 'delete'
  })
}

export function startTrial(trialId) {
  return request({
    url: '/trialMold/' + trialId + '/start',
    method: 'put'
  })
}

export function completeTrial(trialId, data) {
  return request({
    url: '/trialMold/' + trialId + '/complete',
    method: 'put',
    data
  })
}

export function listDelivery(query) {
  return request({
    url: '/delivery/list',
    method: 'get',
    params: query
  })
}

export function getDelivery(id) {
  return request({
    url: '/delivery/' + id,
    method: 'get'
  })
}

export function addDelivery(data) {
  return request({
    url: '/delivery',
    method: 'post',
    data: data
  })
}

export function updateDelivery(data) {
  return request({
    url: '/delivery',
    method: 'put',
    data: data
  })
}

export function delDelivery(ids) {
  return request({
    url: '/delivery/' + ids,
    method: 'delete'
  })
}

export function deliver(deliveryId) {
  return request({
    url: '/delivery/' + deliveryId + '/deliver',
    method: 'put'
  })
}

export function receive(deliveryId, acceptanceResult, acceptanceRemark) {
  return request({
    url: '/delivery/' + deliveryId + '/receive',
    method: 'put',
    params: {
      acceptance_result: acceptanceResult,
      acceptance_remark: acceptanceRemark
    }
  })
}
