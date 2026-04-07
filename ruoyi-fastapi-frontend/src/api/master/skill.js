import request from '@/utils/request'

// 查询技能列表
export function listSkill(query) {
  return request({
    url: '/system/skill/list',
    method: 'get',
    params: query
  })
}

// 查询技能详细
export function getSkill(name) {
  return request({
    url: '/system/skill/' + encodeURIComponent(name),
    method: 'get'
  })
}

// 新增技能
export function addSkill(data) {
  return request({
    url: '/system/skill',
    method: 'post',
    data: data
  })
}

// 修改技能
export function updateSkill(data) {
  return request({
    url: '/system/skill',
    method: 'put',
    data: data
  })
}

// 删除技能
export function delSkill(names) {
  return request({
    url: '/system/skill/' + encodeURIComponent(names),
    method: 'delete'
  })
}
