import request from '@/utils/request'

export function listRejectTransferTask(query) {
  return request({
    url: '/purchase/reject-transfer/list',
    method: 'get',
    params: query
  })
}

export function getRejectTransferTask(id) {
  return request({
    url: '/purchase/reject-transfer/' + id,
    method: 'get'
  })
}

export function confirmRejectTransfer(id, data) {
  return request({
    url: '/purchase/reject-transfer/' + id + '/confirm',
    method: 'post',
    data
  })
}
