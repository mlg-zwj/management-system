import type { BuyerProcurementTask, BuyerQuoteNotification, ProcurementPurchaseOrder, StandardEvent } from "@/lib/api";
import { procurementDocumentLabel } from "@/modules/procurement/procurementDisplayLabels";
import type { BuyerProcurementTaskTimelineItem, BuyerQuoteTimelineItem } from "./types";
import { compactDisplayText, getNumberLike, getRecord, getRecordArray, getString, plainText } from "./utils";

function quoteResultFrom(notification: BuyerQuoteNotification): Record<string, unknown> {
  return getRecord(notification.quoteResult) ?? {};
}

function quoteOrderFrom(notification: BuyerQuoteNotification): ProcurementPurchaseOrder | null {
  const order = getRecord(notification.order);
  if (!order || typeof order.id !== "string") {
    return null;
  }
  return order as ProcurementPurchaseOrder;
}

export function buyerQuoteDetails(notification: BuyerQuoteNotification): Record<string, unknown>[] {
  const order = quoteOrderFrom(notification);
  const payload = getRecord(order?.payload) ?? {};
  const details = payload.details;
  return getRecordArray(details);
}

export function buyerQuoteLinePrices(notification: BuyerQuoteNotification): Record<string, unknown>[] {
  const quoteResult = quoteResultFrom(notification);
  return getRecordArray(quoteResult.linePrices);
}

function quoteLineQuantity(line: Record<string, unknown>, detail: Record<string, unknown> | undefined) {
  return (
    getNumberLike(line.quantity ?? line.qty ?? line.orderQuantity ?? line.order_quantity) ??
    getNumberLike(detail?.quantity ?? detail?.qty ?? detail?.orderQuantity ?? detail?.order_quantity) ??
    1
  );
}

function quoteLineTotal(lines: Record<string, unknown>[], details: Record<string, unknown>[]) {
  let total = 0;
  let hasPrice = false;
  lines.forEach((line, index) => {
    const price = getNumberLike(line.quotedPrice ?? line.unitPrice ?? line.price);
    if (price === null) {
      return;
    }
    total += price * quoteLineQuantity(line, details[index]);
    hasPrice = true;
  });
  return hasPrice && total > 0 ? Math.round((total + Number.EPSILON) * 100) / 100 : null;
}

export function buyerQuoteSummary(notification: BuyerQuoteNotification) {
  const quoteResult = quoteResultFrom(notification);
  const order = quoteOrderFrom(notification);
  const linePrices = buyerQuoteLinePrices(notification);
  const details = buyerQuoteDetails(notification);
  return {
    orderNo: notification.orderNo ?? order?.orderNo ?? "未返回单号",
    supplierName: notification.supplierName ?? "供应商",
    supplierCode: notification.supplierCode ?? "",
    detailCount: notification.detailCount ?? buyerQuoteDetails(notification).length,
    quoteCount: notification.quoteCount ?? 1,
    supplierCount: notification.supplierCount ?? 0,
    quotedAt: notification.quotedAt ?? getString(quoteResult.quotedAt),
    deliveryDate: getString(quoteResult.deliveryDate ?? quoteResult.delivery_date ?? quoteResult.promisedDeliveryDate ?? quoteResult.promised_delivery_date ?? quoteResult.supplierDeliveryDate ?? quoteResult.supplier_delivery_date ?? quoteResult.quoteDeliveryDate ?? quoteResult.quote_delivery_date),
    deliveryDays: getNumberLike(quoteResult.deliveryDays),
    finalConfirmedPrice:
      getNumberLike(quoteResult.finalConfirmedPrice) ??
      getNumberLike(quoteResult.final_confirmed_price) ??
      getNumberLike(quoteResult.totalPrice ?? quoteResult.total_price ?? quoteResult.quoteAmount) ??
      quoteLineTotal(linePrices, details),
    remark: getString(quoteResult.remark),
    status: notification.status ?? order?.status ?? "",
  };
}

export function buyerQuoteSubmissionPayload(notification: BuyerQuoteNotification): Record<string, unknown> {
  const quoteResult = quoteResultFrom(notification);
  const order = getRecord(notification.order) ?? {};
  const payload = getRecord(order.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload);
  const erpExecutionItem = getRecord(payload.erpExecutionItem);
  const assignment = getRecordArray(order.assignments).find((item) => getString(item.id) === notification.orderSupplierId);
  const records = [quoteResult, getRecord(assignment?.reply), getRecord(assignment?.payload), erpExecutionItem, erpPayload, payload, order];
  const pick = (...keys: string[]) => records.flatMap((record) => (record ? keys.map((key) => record[key]) : [])).find((value) => value !== undefined && value !== null && value !== "");
  const summary = buyerQuoteSummary(notification);
  const groupId = pick("groupId", "group_id", "splitGroupId", "split_group_id");
  const supplierId = pick("supplierId", "supplier_id", "partnerId", "partner_id", "externalSupplierId", "external_supplier_id");
  const dispatchId = pick("dispatchId", "dispatch_id", "erpDispatchId", "erp_dispatch_id");
  const quoteLinePrices = buyerQuoteLinePrices(notification);
  const linePrices = quoteLinePrices.length ? quoteLinePrices : (records.map((record) => getRecordArray(record?.linePrices ?? record?.line_prices)).find((items) => items.length > 0) ?? []);
  const pricingMode = pick("pricingMode", "pricing_mode") ?? "supplier_quote";
  const selectedQuote = Object.fromEntries(Object.entries({ ...quoteResult, orderSupplierId: notification.orderSupplierId, dispatchId, supplierId, supplierCode: notification.supplierCode ?? pick("supplierCode", "supplier_code", "partnerCode"), supplierName: notification.supplierName ?? getString(pick("supplierName", "supplier_name", "partnerName", "partner_name")), finalConfirmedPrice: summary.finalConfirmedPrice, deliveryDate: summary.deliveryDate, pricingMode, linePrices }).filter(([, value]) => value !== undefined && value !== null && value !== ""));
  return Object.fromEntries(Object.entries({ eventId: notification.id, requestKey: pick("requestKey", "request_key", "itemKey", "item_key"), purchaseOrderId: notification.purchaseOrderId, orderId: pick("orderId", "order_id", "purchaseOrderErpId", "purchase_order_erp_id"), orderNo: notification.orderNo ?? getString(pick("orderNo", "order_no")), requestNo: notification.requestNo ?? getString(pick("requestNo", "request_no")), groupId, splitGroupId: groupId, groupNo: getString(pick("groupNo", "group_no")), supplierId, partnerId: supplierId, orderSupplierId: notification.orderSupplierId, dispatchId, supplierCode: notification.supplierCode, supplierName: notification.supplierName ?? getString(pick("supplierName", "supplier_name", "partnerName", "partner_name")), finalConfirmedPrice: summary.finalConfirmedPrice, deliveryDate: summary.deliveryDate, pricingMode, linePrices, quoteResults: [selectedQuote], selectedQuote, detailsWithQuotes: buyerQuoteDetails(notification), createOrder: true }).filter(([, value]) => value !== undefined && value !== null && value !== ""));
}

export function canSubmitBuyerQuote(notification: BuyerQuoteNotification) {
  const status = buyerQuoteSummary(notification).status;
  return ["quote_collecting", "awaiting_backend_order", "quote_expired"].includes(status);
}

function buyerQuoteMatchesPurchaseOrder(notification: BuyerQuoteNotification, order: ProcurementPurchaseOrder) {
  const orderIds = concreteOrderIdentifiers(order);
  const quoteIds = concreteQuoteIdentifiers(notification);
  if (quoteIds.some((value) => orderIds.includes(value))) {
    return true;
  }
  if (orderIds.length > 0 || quoteIds.length > 0) {
    return false;
  }
  const orderRequestNo = normalizedIdentifier(order.requestNo);
  const quoteRequestNo = normalizedIdentifier(notification.requestNo);
  return Boolean(orderRequestNo && quoteRequestNo && orderRequestNo === quoteRequestNo);
}

function normalizedIdentifier(value: unknown) {
  if (typeof value !== "string" && typeof value !== "number") {
    return null;
  }
  const text = String(value).trim();
  return text.length > 0 ? text : null;
}

function isConcreteProcurementOrderNo(value: string | null) {
  return value ? /^(PO|PG)/i.test(value) : false;
}

function concreteOrderIdentifiers(order: ProcurementPurchaseOrder) {
  const payload = getRecord(order.payload) ?? {};
  const values = [
    order.id,
    order.orderNo,
    order.externalOrderId,
    order.requestKey,
    payload.orderNo,
    payload.groupNo,
    payload.externalOrderId,
    payload.groupId,
  ];
  const requestNo = normalizedIdentifier(order.requestNo);
  if (isConcreteProcurementOrderNo(requestNo)) {
    values.push(requestNo);
  }
  return values.map(normalizedIdentifier).filter((value): value is string => Boolean(value));
}

function concreteQuoteIdentifiers(notification: BuyerQuoteNotification) {
  const quoteResult = quoteResultFrom(notification);
  const order = getRecord(notification.order) ?? {};
  const payload = getRecord(order.payload) ?? {};
  const values = [
    notification.purchaseOrderId,
    notification.orderNo,
    order.id,
    order.orderNo,
    order.externalOrderId,
    order.requestKey,
    payload.orderNo,
    payload.groupNo,
    payload.externalOrderId,
    payload.groupId,
    quoteResult.orderNo,
    quoteResult.groupNo,
    quoteResult.externalOrderId,
    quoteResult.groupId,
  ];
  const requestNo = normalizedIdentifier(notification.requestNo);
  if (isConcreteProcurementOrderNo(requestNo)) {
    values.push(requestNo);
  }
  return values.map(normalizedIdentifier).filter((value): value is string => Boolean(value));
}

export function canSubmitBuyerQuoteForCurrentOrders(
  notification: BuyerQuoteNotification,
  orders: ProcurementPurchaseOrder[],
  requireCurrentOrder = false,
) {
  const currentOrder = orders.find((order) => buyerQuoteMatchesPurchaseOrder(notification, order));
  if (!currentOrder) {
    return requireCurrentOrder ? false : canSubmitBuyerQuote(notification);
  }
  const payload = getRecord(currentOrder.payload) ?? {};
  const businessStage = compactDisplayText(currentOrder.businessStage ?? payload.businessStage)?.toLowerCase();
  if (businessStage && businessStage !== "quote") {
    return false;
  }
  return canSubmitBuyerQuote({
    ...notification,
    status: currentOrder.status,
    order: currentOrder,
  });
}

export function buyerQuoteTimelineItems(
  sessionState: Record<string, unknown> | undefined,
  events: StandardEvent[],
): BuyerQuoteTimelineItem[] {
  const stateById = new Map<string, BuyerQuoteNotification>();
  const stateNotifications = sessionState?.buyer_quote_notifications;
  if (Array.isArray(stateNotifications)) {
    stateNotifications.forEach((item) => {
      if (item && typeof item === "object" && !Array.isArray(item)) {
        const notification = item as BuyerQuoteNotification;
        if (typeof notification.id === "string") {
          stateById.set(notification.id, notification);
        }
      }
    });
  }

  const byId = new Map<string, BuyerQuoteTimelineItem>();
  for (const event of events) {
    if (event.type !== "workflow.buyer.quote_received") {
      continue;
    }
    const notification = event.payload.notification;
    if (notification && typeof notification === "object" && !Array.isArray(notification)) {
      const eventNotification = notification as BuyerQuoteNotification;
      if (typeof eventNotification.id === "string") {
        byId.set(eventNotification.id, {
          id: eventNotification.id,
          notification: stateById.get(eventNotification.id) ?? eventNotification,
          seq: event.seq,
        });
      }
    }
  }

  let fallbackSeq = Number.MAX_SAFE_INTEGER - 8_000;
  for (const [id, notification] of stateById.entries()) {
    if (!byId.has(id)) {
      byId.set(id, {
        id,
        notification,
        seq: fallbackSeq++,
      });
    }
  }

  return Array.from(byId.values()).sort((left, right) => left.seq - right.seq);
}

export function buyerProcurementTaskTimelineItems(
  sessionState: Record<string, unknown> | undefined,
): BuyerProcurementTaskTimelineItem[] {
  const stateTasks = sessionState?.buyer_procurement_tasks;
  const items: BuyerProcurementTaskTimelineItem[] = [];
  if (Array.isArray(stateTasks)) {
    stateTasks.forEach((item, index) => {
      if (item && typeof item === "object" && !Array.isArray(item)) {
        const task = item as BuyerProcurementTask;
        if (typeof task.id === "string" && isVisibleBuyerProcurementTask(task)) {
          items.push({
            id: task.id,
            task,
            seq: Number.MAX_SAFE_INTEGER - 7_000 + index,
          });
        }
      }
    });
  }
  return items;
}

export function buyerProcurementTaskLabel(task: BuyerProcurementTask) {
  return procurementDocumentLabel([task.orderNo, task.requestNo], "") ?? "";
}

export function isVisibleBuyerProcurementTask(task: BuyerProcurementTask) {
  const label = buyerProcurementTaskLabel(task);
  return ["pending_split", "pending_inquiry", "inquiry_published", "pending_order", "exception_pending"].includes(String(task.status ?? "")) && label.length > 0;
}

export function shouldRefreshBuyerTaskSplitDetail(task: BuyerProcurementTask) {
  const groups = Array.isArray(task.splitGroups) ? task.splitGroups : [];
  const erpPayload = getRecord(task.erpPayload);
  const requestId = plainText(
    task.externalRequestId ?? erpPayload?.externalRequestId ?? erpPayload?.requestId,
    "",
  );
  return task.status === "pending_split" && groups.length <= 1 && /^\d+$/.test(requestId);
}
