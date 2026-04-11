import request from '@/utils/request'
import { download } from '@/utils/request'

function sanitizeQuery(query) {
  const next = {}
  Object.keys(query || {}).forEach((key) => {
    const value = query[key]
    if (value !== undefined && value !== null && value !== '') {
      next[key] = value
    }
  })
  return next
}

export function listEquipment(query) {
  return request({
    url: '/system/equipment/list',
    method: 'get',
    params: sanitizeQuery(query)
  })
}

export function getEquipment(id) {
  return request({
    url: '/system/equipment/' + encodeURIComponent(id),
    method: 'get'
  })
}

export function addEquipment(data) {
  return request({
    url: '/system/equipment',
    method: 'post',
    data
  })
}

export function updateEquipment(data) {
  return request({
    url: '/system/equipment',
    method: 'put',
    data
  })
}

export function delEquipment(id) {
  return request({
    url: '/system/equipment/' + encodeURIComponent(id),
    method: 'delete'
  })
}

export function exportEquipment(query, filename) {
  return download('/system/equipment/export', query, filename || '设备列表.xlsx')
}
