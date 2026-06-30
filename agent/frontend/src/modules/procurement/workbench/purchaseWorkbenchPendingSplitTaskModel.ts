import type { BuyerProcurementTask, ProcurementPurchaseOrder } from "@/lib/api";
import { getRecord, getRecordArray, firstCompactText } from "./utils";

export function pendingSplitTaskFromOrder(
  order: ProcurementPurchaseOrder,
  payload: Record<string, unknown>,
  erpPayload: Record<string, unknown>,
  details: Record<string, unknown>[],
  splitGroups: Record<string, unknown>[],
): BuyerProcurementTask | undefined {
  const erpItem = getRecord(payload.erpExecutionItem) ?? getRecord(erpPayload.erpExecutionItem) ?? {};
  const businessStage = String(order.businessStage ?? payload.businessStage ?? erpPayload.businessStage ?? erpItem.stage ?? "")
    .trim()
    .toLowerCase();
  const status = String(order.status ?? payload.status ?? erpPayload.status ?? erpItem.status ?? "")
    .trim()
    .toLowerCase();
  const priceStatus = String(order.priceStatus ?? payload.priceStatus ?? erpPayload.priceStatus ?? erpItem.priceStatus ?? "")
    .trim()
    .toLowerCase();
  if (businessStage !== "split" && status !== "pending_split" && priceStatus !== "pending_split") {
    return undefined;
  }
  const orderRecord = order as unknown as Record<string, unknown>;
  const requestId = firstCompactText([orderRecord, payload, erpPayload, erpItem], [
    "requestId",
    "request_id",
    "externalRequestId",
    "external_request_id",
    "externalOrderId",
  ]);
  const requestNo = order.requestNo ?? firstCompactText([payload, erpPayload, erpItem], ["requestNo", "request_no"]);
  const taskDetails = getRecordArray(payload.details ?? payload.pendingDetails ?? erpItem.details);
  return {
    id: `erp:split:${requestId ?? requestNo ?? order.id}`,
    source: "erp_authoritative_split",
    status: "pending_split",
    requestKey: order.requestKey ?? `erp:${requestId ?? requestNo ?? order.id}`,
    externalRequestId: requestId,
    externalOrderId: requestId ?? order.externalOrderId,
    orderNo: order.orderNo ?? requestNo ?? "ERP待拆单",
    requestNo,
    orderType: order.orderType ?? "erp_purchase_request",
    priceStatus: "pending_split",
    quoteTtlHours: 24,
    replyTimeoutMinutes: 30,
    details: taskDetails.length > 0 ? taskDetails : details,
    candidateSuppliers: getRecordArray(payload.candidateSuppliers ?? payload.suppliers),
    splitGroups,
    erpPayload: {
      ...erpPayload,
      requestId: requestId ?? erpPayload.requestId,
      requestNo: requestNo ?? erpPayload.requestNo,
    },
  };
}
