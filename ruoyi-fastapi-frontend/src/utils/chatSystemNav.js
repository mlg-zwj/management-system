/**
 * 消息沟通 — 系统通知点击跳转
 * @param {object} extra extraData from chat message
 * @param {boolean} isProcessor
 * @returns {{ path: string, query?: Record<string, string> } | null}
 */
export function getSystemMessageNav(extra, isProcessor) {
  const ex = extra || {}
  const event = ex.event
  if (!event) return null

  const orderId = ex.order_id ?? ex.orderId
  const projectId = ex.project_id ?? ex.projectId
  const invitationId = ex.invitation_id ?? ex.invitationId
  const exceptionId = ex.exception_id ?? ex.exceptionId

  const q = (obj) => {
    const out = {}
    Object.entries(obj).forEach(([k, v]) => {
      if (v != null && v !== '') out[k] = String(v)
    })
    return Object.keys(out).length ? out : undefined
  }

  if (isProcessor) {
    switch (event) {
      case 'inquiry_sent':
        if (invitationId) {
          return { path: '/outsource/processor-inquiry', query: q({ invitation_id: invitationId }) }
        }
        return { path: '/outsource/processor-inquiry', query: q({ status: 'sent' }) }
      case 'order_pending_accept':
        return { path: '/outsource/my-order', query: q({ stage: 'pending_accept', order_id: orderId }) }
      case 'material_ship':
        return { path: '/outsource/material-receipt' }
      case 'product_receipt':
        return { path: '/outsource/product-ship' }
      case 'exception_create':
      case 'exception_resolve':
        return {
          path: '/outsource/processor-exception',
          query: q({
            order_id: orderId,
            exception_id: exceptionId,
            related_doc_no: ex.order_no ?? ex.orderNo ?? ex.related_doc_no ?? ex.relatedDocNo
          })
        }
      default:
        return null
    }
  }

  switch (event) {
    case 'quote_submitted':
      return { path: '/outsource/inquiry', query: q({ project_id: projectId }) }
    case 'order_pending_accept':
    case 'order_accepted':
    case 'order_rejected':
      return { path: '/outsource/order', query: q({ order_id: orderId }) }
    case 'material_ship':
    case 'material_receipt':
      return { path: '/outsource/material-ship', query: q({ order_id: orderId }) }
    case 'product_ship':
    case 'product_receipt':
      return { path: '/outsource/product-receipt' }
    case 'exception_create':
    case 'exception_resolve':
      return {
        path: '/outsource/our-exception',
        query: q({
          order_id: orderId,
          exception_id: exceptionId,
          related_doc_no: ex.order_no ?? ex.orderNo ?? ex.related_doc_no ?? ex.relatedDocNo
        })
      }
    default:
      return null
  }
}

export function hasSystemMessageNav(extra, isProcessor) {
  return !!getSystemMessageNav(extra, isProcessor)
}
