import request from '@/utils/request'

/** 查询工单供料处理数据 */
export function getSupplyInfo(orderId) {
  return request({ url: `/entrust/material-supply/order/${orderId}`, method: 'get' })
}

/** 创建供料发货 */
export function createSupplyShipment(orderId, data) {
  return request({ url: `/entrust/material-supply/order/${orderId}/ship`, method: 'post', data })
}

/** 自动拆分发货（物料库优先，不足走采购直发） */
export function createAutoSplitShipment(orderId, data) {
  return request({ url: `/entrust/material-supply/order/${orderId}/auto-split-ship`, method: 'post', data })
}

/** 查询工单发货记录 */
export function listSupplyShipments(orderId) {
  return request({ url: `/entrust/material-supply/order/${orderId}/shipments`, method: 'get' })
}
