/** 成品发货单状态 */
export const PRODUCT_SHIPMENT_STATUS_LABELS = {
  in_transit: '在途',
  arrival_confirmed: '待到入库',
  partial_received: '部分收货',
  received: '已收货',
}

export const PRODUCT_SHIPMENT_STATUS_TYPES = {
  in_transit: 'warning',
  arrival_confirmed: 'success',
  partial_received: 'info',
  received: 'success',
}

export function productShipmentStatusLabel(status) {
  return PRODUCT_SHIPMENT_STATUS_LABELS[status] || status || '-'
}

export function productShipmentStatusType(status) {
  return PRODUCT_SHIPMENT_STATUS_TYPES[status] || 'info'
}

/** 时间格式：YYYY-MM-DD HH:mm */
export function formatDateTimeMinute(v) {
  if (!v) return '-'
  const cleaned = String(v).replace('T', ' ').replace(/\.\d+/, '').replace(/Z$/, '').trim()
  const m = cleaned.match(/^(\d{4}-\d{2}-\d{2})\s+(\d{1,2}:\d{2})/)
  if (m) return `${m[1]} ${m[2]}`
  return cleaned.slice(0, 16)
}
