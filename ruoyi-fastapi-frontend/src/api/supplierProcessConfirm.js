import request from '@/utils/request'

export function createSupplierProcessConfirm(data) {
  return request({
    url: '/supplier-process-confirm/create',
    method: 'post',
    data
  })
}

export function listSupplierProcessConfirm(query) {
  return request({
    url: '/supplier-process-confirm/list',
    method: 'get',
    params: query
  })
}

export function executeSupplierProcessCancel(data) {
  return request({
    url: '/supplier-process-confirm/cancel/execute',
    method: 'post',
    data
  })
}

export function listSupplierOwnProcessConfirm(query) {
  return request({
    url: '/supplier-process-confirm/supplier/list',
    method: 'get',
    params: query
  })
}

export function confirmSupplierProcess(data) {
  return request({
    url: '/supplier-process-confirm/confirm',
    method: 'post',
    data
  })
}
