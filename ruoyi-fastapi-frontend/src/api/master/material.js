import request from '@/utils/request'

export function listMaterial(query) {
  return request({
    url: '/system/material/list',
    method: 'get',
    params: query
  })
}

export function getMaterial(id) {
  return request({
    url: '/system/material/' + id,
    method: 'get'
  })
}

export function addMaterial(data) {
  return request({
    url: '/system/material',
    method: 'post',
    data: data
  })
}

export function updateMaterial(data) {
  return request({
    url: '/system/material',
    method: 'put',
    data: data
  })
}

export function delMaterial(id) {
  return request({
    url: '/system/material/' + id,
    method: 'delete'
  })
}

export function listMaterialSupplier(query) {
  return request({
    url: '/system/material/supplier/list',
    method: 'get',
    params: query
  })
}

export function listMaterialSupplierOptions(materialId) {
  return request({
    url: '/system/material/supplier/options/' + materialId,
    method: 'get'
  })
}

export function listMaterialRequirementSupplierOptions(requirementId) {
  return request({
    url: '/system/material/supplier/requirement-options/' + requirementId,
    method: 'get'
  })
}

export function listSupplierPartnerOptions() {
  return request({
    url: '/system/material/supplier/partner-options',
    method: 'get'
  })
}

export function addMaterialSupplier(data) {
  return request({
    url: '/system/material/supplier',
    method: 'post',
    data: data
  })
}

export function updateMaterialSupplier(data) {
  return request({
    url: '/system/material/supplier',
    method: 'put',
    data: data
  })
}

export function delMaterialSupplier(id) {
  return request({
    url: '/system/material/supplier/' + id,
    method: 'delete'
  })
}
