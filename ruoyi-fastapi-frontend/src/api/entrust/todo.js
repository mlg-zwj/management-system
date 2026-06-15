import request from '@/utils/request'

// 获取待办列表
export function getTodoList(query) {
  return request({
    url: '/entrust/todo/list',
    method: 'get',
    params: query
  })
}

// 获取待办统计
export function getTodoStats() {
  return request({
    url: '/entrust/todo/stats',
    method: 'get'
  })
}

// 铃铛已读（角标清零）
export function ackTodoBell() {
  return request({
    url: '/entrust/todo/ack-bell',
    method: 'post'
  })
}

// 开始处理待办
export function startTodo(todoId) {
  return request({
    url: '/entrust/todo/' + todoId + '/start',
    method: 'post'
  })
}

// 完成待办
export function completeTodo(todoId, data) {
  return request({
    url: '/entrust/todo/' + todoId + '/complete',
    method: 'post',
    data: data || {}
  })
}

// 催单回复
export function respondFollowup(todoId, data) {
  return request({
    url: '/entrust/todo/' + todoId + '/respond-followup',
    method: 'post',
    data: data
  })
}
