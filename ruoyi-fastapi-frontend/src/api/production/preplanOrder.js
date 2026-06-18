import request from '@/utils/request'

export function listPreplanOrder(query) {
  return request({
    url: '/production/preplanOrder/list',
    method: 'get',
    params: query
  })
}

export function listPreplanOrderCandidates(query) {
  return request({
    url: '/production/preplanOrder/candidates',
    method: 'get',
    params: query
  })
}

export function generatePreplanOrder(data) {
  return request({
    url: '/production/preplanOrder/generate',
    method: 'post',
    data
  })
}

export function syncPreplanOrder(id) {
  return request({
    url: '/production/preplanOrder/sync/' + id,
    method: 'post'
  })
}

export function discardPreplanOrder(id, data = {}) {
  return request({
    url: '/production/preplanOrder/discard/' + id,
    method: 'post',
    data
  })
}

export function convertPreplanOrder(id) {
  return convertPreplanOrders({ ids: [id] })
}

export function convertPreplanOrders(data) {
  return request({
    url: '/production/preplanOrder/convert',
    method: 'post',
    data
  })
}
