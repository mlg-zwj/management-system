import request from '@/utils/request'

// 查询零件列表
export function listPart(query) {
  return request({
    url: '/system/part/list',
    method: 'get',
    params: query
  })
}

// 查询零件详细
export function getPart(partId) {
  return request({
    url: '/system/part/' + partId,
    method: 'get'
  })
}

// 新增零件
export function addPart(data) {
  return request({
    url: '/system/part',
    method: 'post',
    data: data
  })
}

// 修改零件
export function updatePart(data) {
  return request({
    url: '/system/part',
    method: 'put',
    data: data
  })
}

// 删除零件
export function delPart(partId) {
  return request({
    url: '/system/part/' + partId,
    method: 'delete'
  })
}

// 导入零件Excel
export function importPart(file, moldId) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('mold_id', moldId)
  return request({
    url: '/system/part/import',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

export function listPartNcRequirements(partId) {
  return request({
    url: '/system/part/' + partId + '/ncRequirements',
    method: 'get'
  })
}

export function addPartNcRequirement(data) {
  return request({
    url: '/system/part/ncRequirement',
    method: 'post',
    data
  })
}

export function updatePartNcRequirement(data) {
  return request({
    url: '/system/part/ncRequirement',
    method: 'put',
    data
  })
}

export function delPartNcRequirement(ids) {
  return request({
    url: '/system/part/ncRequirement/' + ids,
    method: 'delete'
  })
}
