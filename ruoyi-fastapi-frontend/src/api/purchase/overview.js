import { listPurchaseArrivalConfirm } from '@/api/purchase/arrivalConfirm'
import {
  listPurchaseSupplierDelivery,
  listPurchaseSupplierDeliveryException,
} from '@/api/purchase/supplierDelivery'

export async function getPurchaseOverviewSnapshot() {
  const [
    shippingResponse,
    partialDeliveryResponse,
    pendingArrivalResponse,
    partialArrivalResponse,
    exceptionResponse,
  ] = await Promise.all([
    listPurchaseSupplierDelivery({ pageNum: 1, pageSize: 5, status: 'shipping' }),
    listPurchaseSupplierDelivery({ pageNum: 1, pageSize: 5, status: 'partial_received' }),
    listPurchaseArrivalConfirm({ pageNum: 1, pageSize: 5, arrivalStatus: 'pending_arrival_confirm' }),
    listPurchaseArrivalConfirm({ pageNum: 1, pageSize: 5, arrivalStatus: 'partial_arrival_confirmed' }),
    listPurchaseSupplierDeliveryException({ pageNum: 1, pageSize: 5, processStatus: 'processing' }),
  ])

  return {
    shippingResponse,
    partialDeliveryResponse,
    pendingArrivalResponse,
    partialArrivalResponse,
    exceptionResponse,
  }
}
