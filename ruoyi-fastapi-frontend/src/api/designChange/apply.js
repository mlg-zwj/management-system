import request from '@/utils/request'

export function listDesignChange(query) {
  return request({
    url: '/designChange/apply/list',
    method: 'get',
    params: query
  })
}

export function getDesignChange(id) {
  return request({
    url: '/designChange/apply/' + id,
    method: 'get'
  })
}

export function addDesignChange(data) {
  return request({
    url: '/designChange/apply',
    method: 'post',
    data: data
  })
}

export function updateDesignChange(data) {
  return request({
    url: '/designChange/apply',
    method: 'put',
    data: data
  })
}

export function delDesignChange(id) {
  return request({
    url: '/designChange/apply/' + id,
    method: 'delete'
  })
}

export function submitDesignChange(id) {
  return request({
    url: '/designChange/apply/submit/' + id,
    method: 'post'
  })
}

export function reviewDesignChange(data) {
  return request({
    url: '/designChange/apply/review',
    method: 'post',
    data: data
  })
}

export function confirmDesignChange(data) {
  return request({
    url: '/designChange/apply/confirm',
    method: 'post',
    data: data
  })
}

export function listDesignChangeItem(changeId) {
  return request({
    url: '/designChange/apply/item/list/' + changeId,
    method: 'get'
  })
}

export function addDesignChangeItem(data) {
  return request({
    url: '/designChange/apply/item',
    method: 'post',
    data: data
  })
}

export function batchAddDesignChangeItem(data) {
  return request({
    url: '/designChange/apply/item/batch',
    method: 'post',
    data: data
  })
}

export function updateDesignChangeItem(data) {
  return request({
    url: '/designChange/apply/item',
    method: 'put',
    data: data
  })
}

export function delDesignChangeItem(id) {
  return request({
    url: '/designChange/apply/item/' + id,
    method: 'delete'
  })
}

export function executeDesignChangeItem(data) {
  return request({
    url: '/designChange/apply/item/execute',
    method: 'post',
    data: data
  })
}

export function analyzeDesignChangeImpact(params) {
  return request({
    url: '/designChange/apply/analyze',
    method: 'get',
    params: params
  })
}
