import request from '@/utils/request'

export function listUploadBatch(query) {
  return request({
    url: '/entrust/upload/list',
    method: 'get',
    params: query
  })
}

export function getUploadBatch(batchId) {
  return request({
    url: '/entrust/upload/' + batchId,
    method: 'get'
  })
}

export function parseUploadExcel(formData) {
  return request({
    url: '/entrust/upload/parse',
    method: 'post',
    data: formData,
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000,
  })
}

export function deleteUploadBatch(batchId) {
  return request({
    url: '/entrust/upload/' + batchId,
    method: 'delete'
  })
}

export function refreshUploadPrices(batchId) {
  return request({
    url: '/entrust/upload/' + batchId + '/refresh-prices',
    method: 'post',
    timeout: 120000,
  })
}

export function ensureUploadDrawings(batchId) {
  return request({
    url: '/entrust/upload/' + batchId + '/ensure-drawings',
    method: 'post',
    timeout: 300000,
  })
}

export function updateUploadLine(lineId, data) {
  return request({
    url: '/entrust/upload/line/' + lineId,
    method: 'put',
    data: data
  })
}

export function addUploadLine(batchId, data) {
  return request({
    url: '/entrust/upload/' + batchId + '/line',
    method: 'post',
    data: data
  })
}

export function deleteUploadLine(lineId) {
  return request({
    url: '/entrust/upload/line/' + lineId,
    method: 'delete'
  })
}

export function createInquiryFromBatch(batchId, data) {
  return request({
    url: '/entrust/upload/' + batchId + '/create-inquiry',
    method: 'post',
    data: data
  })
}
