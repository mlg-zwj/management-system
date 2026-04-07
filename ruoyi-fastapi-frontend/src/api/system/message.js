import request from '@/utils/request'

// 查询统一消息列表
export function listMessage(query) {
  return request({
    url: '/system/message/list',
    method: 'get',
    params: query
  })
}

// 查询统一消息详情
export function getMessageDetail(query) {
  return request({
    url: '/system/message/detail',
    method: 'get',
    params: query
  })
}

// 标记消息已读
export function markMessageRead(data) {
  return request({
    url: '/system/message/read',
    method: 'put',
    data
  })
}

// 全部标记已读
export function markAllMessageRead() {
  return request({
    url: '/system/message/readAll',
    method: 'put'
  })
}
