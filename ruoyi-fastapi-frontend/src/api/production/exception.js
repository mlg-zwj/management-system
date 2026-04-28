import request from '@/utils/request'

export function listProductionException(query) {
  return request({
    url: '/production/exception/list',
    method: 'get',
    params: query
  })
}

export function getProductionException(id) {
  return request({
    url: '/production/exception/' + id,
    method: 'get'
  })
}

export function addProductionException(data) {
  return request({
    url: '/production/exception',
    method: 'post',
    data
  })
}

export function updateProductionException(data) {
  return request({
    url: '/production/exception/update',
    method: 'post',
    data
  })
}

export function delProductionException(id) {
  return request({
    url: '/production/exception/' + id,
    method: 'delete'
  })
}
