import type { BuyerQuoteNotification, ProcurementOrderAssignment } from "@/lib/api";

import { getNumberLike, getRecord, getRecordArray, getString, plainText } from "./utils";

export function quoteNotificationFromAssignment(
  assignment: ProcurementOrderAssignment,
  reply: Record<string, unknown>,
  payload: Record<string, unknown>,
  finalConfirmedPrice: number | string | null,
): BuyerQuoteNotification | null {
  const status = String(assignment.status || "").toLowerCase();
  const nestedReply = getRecord(reply.reply) ?? {};
  const quote = getRecord(reply.quote) ?? {};
  const records = [reply, nestedReply, quote, payload];
  const linePrices =
    records
      .map((record) => getRecordArray(record.linePrices ?? record.line_prices))
      .find((items) => items.length > 0) ?? [];
  const hasQuote =
    ["quoted", "quote_replied", "quote_submitted", "submitted_to_erp"].includes(status) ||
    finalConfirmedPrice !== null ||
    linePrices.length > 0;
  if (!hasQuote) {
    return null;
  }

  const orderRecord = getRecord(assignment.order) ?? {};
  const orderPayload = getRecord(orderRecord.payload) ?? {};
  const erpExecutionItem = getRecord(payload.erpExecutionItem ?? orderPayload.erpExecutionItem);
  const executionStage = String(
    payload.businessStage ??
      payload.stage ??
      erpExecutionItem?.stage ??
      orderRecord.businessStage ??
      orderPayload.businessStage ??
      "",
  ).trim().toLowerCase();
  const executionStatus = String(
    payload.status ??
      erpExecutionItem?.status ??
      orderRecord.status ??
      orderPayload.status ??
      "",
  ).trim().toLowerCase();
  if (
    ["price_approval", "award", "order", "purchase", "followup"].includes(executionStage) ||
    ["price_approval_pending", "pending_pricing_confirm"].includes(executionStatus)
  ) {
    return null;
  }
  const details = getRecordArray(payload.details ?? payload.groupDetails ?? orderPayload.details);
  const candidateSuppliers = getRecordArray(payload.candidateSuppliers ?? payload.suppliers);
  const purchaseOrderId = plainText(
    payload.itemKey ?? payload.requestKey ?? assignment.purchaseOrderId ?? orderRecord.id,
    assignment.purchaseOrderId || assignment.id,
  );
  const orderNo = getString(payload.groupNo ?? payload.orderNo ?? orderRecord.orderNo);
  const requestNo = getString(payload.requestNo ?? orderRecord.requestNo);
  const deliveryDate = getString(
    reply.deliveryDate ??
      reply.delivery_date ??
      nestedReply.deliveryDate ??
      nestedReply.delivery_date ??
      quote.deliveryDate ??
      quote.delivery_date,
  );
  const deliveryDays = getNumberLike(
    reply.deliveryDays ?? reply.delivery_days ?? nestedReply.deliveryDays ?? nestedReply.delivery_days,
  );
  const quoteResult = Object.fromEntries(
    Object.entries({
      ...reply,
      ...nestedReply,
      ...quote,
      finalConfirmedPrice,
      deliveryDate,
      deliveryDays,
      linePrices,
      supplierId: assignment.supplierId,
      supplierCode: assignment.supplierCode,
      supplierName: assignment.supplierName,
      groupId: payload.groupId ?? payload.splitGroupId,
      splitGroupId: payload.groupId ?? payload.splitGroupId,
      dispatchId: payload.dispatchId ?? payload.erpDispatchId,
      pricingMode: payload.pricingMode ?? "supplier_quote",
    }).filter(([, value]) => value !== undefined && value !== null && value !== ""),
  );

  return {
    id: `erp-quote:${assignment.id}`,
    purchaseOrderId,
    orderSupplierId: assignment.id,
    orderNo,
    requestNo,
    status: "quote_collecting",
    supplierCode: assignment.supplierCode ?? null,
    supplierName: assignment.supplierName ?? null,
    detailCount: details.length || getNumberLike(payload.detailCount ?? payload.itemCount),
    supplierCount: candidateSuppliers.length || null,
    quoteCount: 1,
    quotedAt: assignment.repliedAt ?? getString(reply.quotedAt ?? nestedReply.quotedAt),
    quoteExpiresAt: assignment.deadlineAt,
    quoteResult,
    order: {
      ...orderRecord,
      id: purchaseOrderId,
      orderNo: orderNo ?? purchaseOrderId,
      requestNo,
      payload: {
        ...orderPayload,
        ...payload,
        details,
      },
      assignments: [assignment],
    },
  };
}
