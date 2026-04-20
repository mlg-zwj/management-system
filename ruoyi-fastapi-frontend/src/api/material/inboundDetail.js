import request from '@/utils/request'

export function listMaterialInboundDetail(query) {
  return request({
    url: '/material/inbound/detail/list',
    method: 'get',
    params: query
  })
}

export function listMaterialInboundDetailByInboundId(inboundId) {
  return request({
    url: `/material/inbound/detail/byInboundId/${inboundId}`,
    method: 'get'
  })
}
