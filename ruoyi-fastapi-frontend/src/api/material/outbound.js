import request from '@/utils/request'

export function listMaterialOutboundBatches(query) {
  return request({
    url: '/material/mobile/batches',
    method: 'get',
    params: query
  })
}

export function listMaterialOutboundRecent(query) {
  return request({
    url: '/material/mobile/outbound/list',
    method: 'get',
    params: query
  })
}

export function saveMaterialOutbound(data) {
  return request({
    url: '/material/mobile/outbound/save',
    method: 'post',
    data
  })
}
