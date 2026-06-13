import request from '@/utils/request'

export function getPartStatus(query) {
  return request({
    url: '/part-status/query',
    method: 'get',
    params: query
  })
}

export function getPartProcessingStatus(query) {
  return request({
    url: '/part-status/processing',
    method: 'get',
    params: query
  })
}
