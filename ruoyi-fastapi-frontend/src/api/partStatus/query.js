import request from '@/utils/request'

export function getPartStatus(query) {
  return request({
    url: '/part-status/query',
    method: 'get',
    params: query
  })
}
