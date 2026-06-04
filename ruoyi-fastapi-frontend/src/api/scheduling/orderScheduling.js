import http from '@/api/scheduling'

export function fetchOrderSchedulingOrders() {
  return http.get('/scheduling/api/order-scheduling/orders/')
}

export function fetchOrderSchedulingParts(order, expandSameMold = false) {
  return http.get('/scheduling/api/order-scheduling/parts/', {
    params: {
      order,
      expand_same_mold: expandSameMold ? 1 : 0,
    },
  })
}

export function fetchOrderSchedulingOperations(item, order) {
  return http.get('/scheduling/api/order-scheduling/operations/', {
    params: {
      item,
      order: order || undefined,
    },
  })
}

export function runOrderSchedulingAction(order, part, action) {
  return http.post('/scheduling/api/order-scheduling/action/', {
    order,
    part,
    action,
  })
}

export function runOrderSchedulingBatchAction(orders, action) {
  return http.post('/scheduling/api/order-scheduling/batch-action/', {
    orders,
    action,
  })
}

