import request from '@/utils/request'
import { download } from '@/utils/request'

// 查询设备列表
export function listEquipment(query) {
  return request({
    url: '/system/equipment/list',
    method: 'get',
    params: query
  })
}

// 查询设备详细
export function getEquipment(id) {
  return request({
    url: '/system/equipment/' + id,
    method: 'get'
  })
}

// 新增设备
export function addEquipment(data) {
  return request({
    url: '/system/equipment',
    method: 'post',
    data: data
  })
}

// 修改设备
export function updateEquipment(data) {
  return request({
    url: '/system/equipment',
    method: 'put',
    data: data
  })
}

// 删除设备
export function delEquipment(id) {
  return request({
    url: '/system/equipment/' + id,
    method: 'delete'
  })
}

// 导入主资源Excel
export function importEquipment(file) {
  const formData = new FormData()
  formData.append('file', file)
  return request({
    url: '/system/equipment/import',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    timeout: 120000
  })
}

// 导出主资源Excel
export function exportEquipment(query, filename) {
  return download('/system/equipment/export', query, filename || '设备列表.xlsx')
}

// 获取设备关联的工序列表
export function getEquipmentOperations(equipmentId) {
  return request({
    url: '/system/equipment/' + equipmentId + '/operations',
    method: 'get'
  })
}

// 更新设备关联的工序列表
export function updateEquipmentOperations(equipmentId, data) {
  return request({
    url: '/system/equipment/' + equipmentId + '/operations',
    method: 'put',
    data: data
  })
}

// 获取设备的不可用时段列表
export function getEquipmentUnavailable(equipmentId) {
  return request({
    url: '/system/equipment/' + equipmentId + '/unavailable',
    method: 'get'
  })
}

// 新增不可用时段
export function addEquipmentUnavailable(data) {
  return request({
    url: '/system/equipment/unavailable',
    method: 'post',
    data: data
  })
}

// 删除不可用时段
export function delEquipmentUnavailable(unavailableId) {
  return request({
    url: '/system/equipment/unavailable/' + unavailableId,
    method: 'delete'
  })
}
