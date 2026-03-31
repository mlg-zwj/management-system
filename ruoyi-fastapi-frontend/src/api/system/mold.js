import request from '@/utils/request'

// 查询模具列表
export function listMold(query) {
  return request({
    url: '/system/mold/list',
    method: 'get',
    params: query
  })
}

// 查询模具详细
export function getMold(moldId) {
  return request({
    url: '/system/mold/' + moldId,
    method: 'get'
  })
}

// 新增模具
export function addMold(data) {
  return request({
    url: '/system/mold',
    method: 'post',
    data: data
  })
}

// 修改模具
export function updateMold(data) {
  return request({
    url: '/system/mold',
    method: 'put',
    data: data
  })
}

// 删除模具
export function delMold(moldId) {
  return request({
    url: '/system/mold/' + moldId,
    method: 'delete'
  })
}

// 查询模具金额信息
export function getMoldAmount(moldId) {
  return request({
    url: '/system/mold/amount/' + moldId,
    method: 'get'
  })
}

// 查询模具金额列表
export function listMoldAmountByMoldId(moldId) {
  return request({
    url: '/system/mold/amount/list/mold/' + moldId,
    method: 'get'
  })
}

// 查询项目下模具金额列表
export function listMoldAmount(projectId) {
  return request({
    url: '/system/mold/amount/list/' + projectId,
    method: 'get'
  })
}

// 新增模具金额
export function addMoldAmount(data) {
  return request({
    url: '/system/mold/amount',
    method: 'post',
    data: data
  })
}

// 修改模具金额
export function updateMoldAmount(data) {
  return request({
    url: '/system/mold/amount',
    method: 'put',
    data: data
  })
}

// 删除模具金额
export function delMoldAmount(amountId) {
  return request({
    url: '/system/mold/amount/' + amountId,
    method: 'delete'
  })
}
