import request from '@/utils/request'
import { download } from '@/utils/request'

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

// 发起零件委外
export function launchPartOutsource(partId) {
  return request({
    url: '/system/part/' + partId + '/launch-part-outsource',
    method: 'post'
  })
}

// 批量发起零件委外
export function batchLaunchPartOutsource(data) {
  return request({
    url: '/system/part/batch-launch-part-outsource',
    method: 'post',
    data: data
  })
}

// 重校验零件
export function recheckPart(partId) {
  return request({
    url: '/system/part/' + partId + '/recheck',
    method: 'post'
  })
}

// 查询零件关联工序及程序单校验结果
export function getPartProcessOperations(partId) {
  return request({
    url: '/system/part/' + partId + '/operations',
    method: 'get'
  })
}

// 查询零件 NC 程序附件
export function getPartNcProgramAttachments(partId) {
  return request({
    url: '/system/part/' + partId + '/nc-program-attachments',
    method: 'get'
  })
}

// 预览零件 NC 程序附件
export function previewPartNcProgramAttachment(partId, fileName) {
  return request({
    url: '/system/part/' + partId + '/nc-program-attachments/preview',
    method: 'get',
    params: { fileName }
  })
}

// 查询零件关联的钢料需求
export function listMaterialRequirementByPart(partId) {
  return request({
    url: '/system/materialRequirement/part/' + partId,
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

// 导出零件
export function exportPartByMold(data, filename) {
  return download('/system/part/exportByMold', data, filename)
}

// 导入零件 JSON
export function importPartJson(file) {
  const formData = new FormData()
  formData.append('file', file)
  return request({
    url: '/system/part/import-json',
    method: 'post',
    data: formData,
    timeout: 10 * 60 * 1000,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}
