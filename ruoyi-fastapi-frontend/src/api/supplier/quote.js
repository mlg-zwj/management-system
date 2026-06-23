import request from '@/utils/request'

export function listSupplierQuoteTask(query) {
  return request({
    url: '/supplier/quote-task/list',
    method: 'get',
    params: query
  })
}

export function submitSupplierQuoteTask(id, data) {
  return request({
    url: '/supplier/quote-task/' + id + '/submit',
    method: 'post',
    data
  })
}
