import request from '@/utils/request'

export function getProductionDriveCascadeTree(params) {
  return request({
    url: '/production/drive/cascade-tree',
    method: 'get',
    params
  })
}

export function getProductionDriveNodeDetail(params) {
  return request({
    url: '/production/drive/node-detail',
    method: 'get',
    params
  })
}
