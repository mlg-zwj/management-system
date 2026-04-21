import request from '@/utils/request'

// 查询物料需求列表
export function listMaterialRequirement(query) {
  return request({
    url: '/system/materialRequirement/list',
    method: 'get',
    params: query
  })
}

// 查询模具下的物料需求
export function listMaterialRequirementByMold(moldId) {
  return request({
    url: '/system/materialRequirement/mold/' + moldId,
    method: 'get'
  })
}

// 手动同步模具共料需求
export function syncMaterialRequirementByMold(moldId) {
  return request({
    url: '/system/materialRequirement/sync/mold/' + moldId,
    method: 'post'
  })
}
