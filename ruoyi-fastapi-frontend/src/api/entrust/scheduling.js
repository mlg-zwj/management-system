import request from '@/utils/request'

// 接收排产推送数据
export function importSchedulingData(data) {
  return request({
    url: '/entrust/scheduling/import',
    method: 'post',
    data: data
  })
}

// 查询排产推送批次列表
export function listSchedulingBatches(params) {
  return request({
    url: '/entrust/scheduling/batches',
    method: 'get',
    params: params
  })
}

// 查询批次明细行
export function getSchedulingLines(batchId, params) {
  return request({
    url: '/entrust/scheduling/batch/' + batchId + '/lines',
    method: 'get',
    params: params
  })
}

// 决策：将排产推送数据创建为委外项目
export function decideSchedulingBatch(batchId, data) {
  return request({
    url: '/entrust/scheduling/batch/' + batchId + '/decide',
    method: 'post',
    data: data || {}
  })
}
