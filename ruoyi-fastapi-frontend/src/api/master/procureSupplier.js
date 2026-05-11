import request from '@/utils/request'

export function listProcureSupplier(query) {
  return request({
    url: '/master/supplier/list',
    method: 'get',
    params: query
  })
}

export function getProcureSupplier(id) {
  return request({
    url: '/master/supplier/' + id,
    method: 'get'
  })
}

export function addProcureSupplier(data) {
  return request({
    url: '/master/supplier',
    method: 'post',
    data
  })
}

export function updateProcureSupplier(data) {
  return request({
    url: '/master/supplier',
    method: 'put',
    data
  })
}

export function delProcureSupplier(ids) {
  return request({
    url: '/master/supplier/' + ids,
    method: 'delete'
  })
}

export function toggleProcureSupplier(id, status) {
  return request({
    url: '/master/supplier/' + id + '/toggle/' + status,
    method: 'put'
  })
}
