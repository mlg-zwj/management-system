import request from '@/utils/request'

export function listMessage(query) {
  return request({
    url: '/system/message/list',
    method: 'get',
    params: query
  })
}

export function getMessageDetail(query) {
  return request({
    url: '/system/message/detail',
    method: 'get',
    params: query
  })
}

export function markMessageRead(data) {
  return request({
    url: '/system/message/read',
    method: 'put',
    data
  })
}

export function markAllMessageRead() {
  return request({
    url: '/system/message/readAll',
    method: 'put'
  })
}

export function hardDeleteMessage(ids) {
  return request({
    url: '/system/message/hardDelete/' + ids,
    method: 'delete'
  })
}
