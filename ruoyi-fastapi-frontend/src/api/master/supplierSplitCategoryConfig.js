import request from '@/utils/request'

export function listSupplierSplitCategoryConfig(query) {
  return request({
    url: '/master/supplierSplitCategoryConfig/list',
    method: 'get',
    params: query
  })
}

export function addSupplierSplitCategoryConfig(data) {
  return request({
    url: '/master/supplierSplitCategoryConfig',
    method: 'post',
    data
  })
}

export function updateSupplierSplitCategoryConfig(data) {
  return request({
    url: '/master/supplierSplitCategoryConfig',
    method: 'put',
    data
  })
}
