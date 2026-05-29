export const ORDER_STATUS_LABELS = {
  open: '进行中',
  closed: '已结案',
  cancelled: '已取消',
  rejected: '已拒绝',
}

export const ORDER_STAGE_LABELS = {
  pending_accept: '待接单',
  accepted: '已接单',
  material_receiving: '原料收货',
  producing: '生产中',
  shipping: '成品在途',
  delivered: '已交付',
}

export function displayOrderStatus(row) {
  if (row.status === 'rejected') return '已拒绝'
  if (row.status === 'cancelled') return '已取消'
  if (row.status === 'closed' || row.stage === 'delivered') return '已交付'
  return ORDER_STAGE_LABELS[row.stage] || row.stage || row.status || '-'
}

export function isPendingAccept(row) {
  return row.status === 'open' && row.stage === 'pending_accept'
}
