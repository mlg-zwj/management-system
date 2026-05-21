import request from '@/utils/request'
import { download } from '@/utils/request'

// 查询物料清单列表
export function listBom(query) {
  return request({
    url: '/system/bom/list',
    method: 'get',
    params: query
  })
}

// 查询物料清单详细
export function getBom(bomId) {
  return request({
    url: '/system/bom/' + bomId,
    method: 'get'
  })
}

// 新增物料清单
export function addBom(data) {
  return request({
    url: '/system/bom',
    method: 'post',
    data: data
  })
}

// 修改物料清单
export function updateBom(data) {
  return request({
    url: '/system/bom',
    method: 'put',
    data: data
  })
}

// 删除物料清单
export function delBom(bomId) {
  return request({
    url: '/system/bom/' + bomId,
    method: 'delete'
  })
}

export function getBomMoldSummaryReport(query) {
  return request({
    url: '/system/bom/report/mold-summary',
    method: 'get',
    params: query
  })
}

export function getBomMaterialSummaryReport(query) {
  return request({
    url: '/system/bom/report/material-summary',
    method: 'get',
    params: query
  })
}

export function getBomPurchaseProgressReport(query) {
  return request({
    url: '/system/bom/report/purchase-progress',
    method: 'get',
    params: query
  })
}

export function getBomPendingPurchaseReport(query) {
  return request({
    url: '/system/bom/report/pending-purchase',
    method: 'get',
    params: query
  })
}

export function exportBomByMold(data, filename) {
  return download('/system/bom/exportByMold', data, filename)
}

export function importBomByMold(data) {
  return request({
    url: '/system/bom/importByMold',
    method: 'post',
    data,
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000
  })
}
