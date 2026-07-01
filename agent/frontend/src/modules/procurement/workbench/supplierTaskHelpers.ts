import type { BuyerQuoteNotification, ProcurementOrderAssignment, ProcurementPurchaseOrder } from "@/lib/api";
import type {
  BuyerQuoteTimelineItem,
  PurchaseWorkbenchSupplierTask,
} from "./types";
import { getNumberLike, getRecord, getRecordArray, getString, plainText } from "./utils";
import {
  purchaseWorkbenchSupplierStatusLabel,
  purchaseWorkbenchSupplierStatusRank,
} from "./purchaseWorkbenchSupplierTaskStateModel";
import { quoteNotificationFromAssignment } from "./supplierQuoteNotificationModel";

export {
  purchaseWorkbenchSupplierStatusLabel,
  purchaseWorkbenchSupplierStatusRank,
  purchaseWorkbenchSupplierTaskHasQuote,
  purchaseWorkbenchSupplierTaskIsAccepted,
  purchaseWorkbenchSupplierTaskIsAcceptanceCandidate,
  purchaseWorkbenchSupplierTaskIsRejectedOrClosed,
  purchaseWorkbenchVisibleSupplierTasks,
} from "./purchaseWorkbenchSupplierTaskStateModel";

function quoteResultFrom(notification: BuyerQuoteNotification): Record<string, unknown> {
  return getRecord(notification.quoteResult) ?? {};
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

function normalizedAcceptanceStatus(value: unknown, fallback: string) {
  const normalized = String(value ?? "").trim().toLowerCase();
  if (["1", "accepted", "order_accepted", "supplier_order_accepted", "已接单"].includes(normalized)) {
    return "accepted";
  }
  if (["rejected", "order_rejected", "supplier_rejected", "已拒单", "拒单", "已拒绝"].includes(normalized)) {
    return "rejected";
  }
  if (["delivery_created", "supplier_delivery_created", "shipment_created"].includes(normalized)) {
    return "delivery_created";
  }
  if (["shipping", "delivering", "arrival_pending", "发货中"].includes(normalized)) {
    return "shipping";
  }
  if (
    [
      "awaiting_supplier_acceptance",
      "accept_pending",
      "pending_acceptance",
      "published",
      "待接单",
      "待供应商接单",
    ].includes(normalized)
  ) {
    return "pending_acceptance";
  }
  return normalized || fallback;
}

function finalConfirmedPriceFromRecords(records: Array<Record<string, unknown> | null | undefined>) {
  for (const record of records) {
    if (!record) {
      continue;
    }
    const price = getNumberLike(
      record.finalConfirmedPrice ??
        record.final_confirmed_price ??
        record.totalPrice ??
        record.total_price ??
        record.totalAmount ??
        record.total_amount ??
        record.quoteAmount ??
        record.quote_amount ??
        record.price,
    );
    if (price !== null) {
      return price;
    }
  }
  return null;
}

function purchaseOrderTotalFallbackEnabled(order: ProcurementPurchaseOrder) {
  const payload = getRecord(order.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload) ?? {};
  const erpExecutionItem = getRecord(payload.erpExecutionItem ?? erpPayload.erpExecutionItem) ?? {};
  const values = [
    order.businessStage,
    order.priceStatus,
    order.status,
    payload.businessStage,
    payload.priceStatus,
    payload.status,
    erpPayload.businessStage,
    erpPayload.priceStatus,
    erpPayload.status,
    erpExecutionItem.stage,
    erpExecutionItem.status,
  ].map((value) => String(value ?? "").trim().toLowerCase());
  return values.some((value) =>
    [
      "purchase",
      "order",
      "followup",
      "priced",
      "awarded",
      "awaiting_supplier_acceptance",
      "pending_acceptance",
      "accepted",
      "order_accepted",
      "supplier_order_accepted",
      "delivery_created",
      "supplier_delivery_created",
      "shipping",
      "delivering",
      "arrival_pending",
    ].includes(value),
  );
}

function detailTotalAmount(record: Record<string, unknown>) {
  const direct = getNumberLike(
    record.totalPrice ??
      record.total_price ??
      record.lineAmount ??
      record.line_amount ??
      record.totalAmount ??
      record.total_amount ??
      record.amount,
  );
  if (direct !== null) {
    return direct;
  }
  const unitPrice = getNumberLike(
    record.unitPrice ??
      record.unit_price ??
      record.finalConfirmedPrice ??
      record.final_confirmed_price ??
      record.price,
  );
  if (unitPrice === null) {
    return null;
  }
  const quantity =
    getNumberLike(record.quantity ?? record.qty ?? record.orderQuantity ?? record.order_quantity) ?? 1;
  return Math.round(unitPrice * quantity * 100) / 100;
}

function nestedDetailTotalAmount(records: Array<Record<string, unknown> | null | undefined>) {
  const detailKeys = [
    "details",
    "groupDetails",
    "group_details",
    "orderDetails",
    "order_details",
    "purchaseOrderDetails",
    "purchase_order_details",
    "items",
  ];
  let total = 0;
  let matched = false;
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of detailKeys) {
      for (const detail of getRecordArray(record[key])) {
        const amount = detailTotalAmount(detail);
        if (amount === null) {
          continue;
        }
        total += amount;
        matched = true;
      }
    }
  }
  return matched ? Math.round(total * 100) / 100 : null;
}

function purchaseOrderTotalAmount(order: ProcurementPurchaseOrder) {
  if (!purchaseOrderTotalFallbackEnabled(order)) {
    return null;
  }
  const payload = getRecord(order.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload) ?? {};
  const erpExecutionItem = getRecord(payload.erpExecutionItem ?? erpPayload.erpExecutionItem);
  const records = [
    order as unknown as Record<string, unknown>,
    payload,
    erpPayload,
    erpExecutionItem,
  ];
  return finalConfirmedPriceFromRecords(records) ?? nestedDetailTotalAmount(records);
}

function assignmentFinalConfirmedPrice(
  assignment: ProcurementOrderAssignment,
  reply: Record<string, unknown>,
  payload: Record<string, unknown>,
) {
  const order = getRecord(assignment.order);
  const orderPayload = getRecord(order?.payload);
  const priceSources = [
    reply, getRecord(reply.reply), getRecord(reply.quote),
    payload, getRecord(payload.reply), getRecord(payload.quote), getRecord(payload.awardPayload),
    getRecord(payload.award_payload), getRecord(payload.acceptedSupplier), getRecord(payload.accepted_supplier),
    getRecord(payload.supplier), order, orderPayload, getRecord(orderPayload?.awardPayload),
    getRecord(orderPayload?.award_payload), getRecord(orderPayload?.acceptedSupplier),
    getRecord(orderPayload?.accepted_supplier), getRecord(orderPayload?.supplier),
  ];
  return finalConfirmedPriceFromRecords(priceSources);
}

function purchaseWorkbenchSupplierTaskFromAssignment(
  assignment: ProcurementOrderAssignment,
): PurchaseWorkbenchSupplierTask {
  const reply = getRecord(assignment.reply) ?? {};
  const payload = getRecord(assignment.payload) ?? {};
  const status = assignment.status;
  const finalConfirmedPrice = assignmentFinalConfirmedPrice(assignment, reply, payload);
  const isQuoteDispatch =
    payload.requiresPrice !== false &&
    ["published", "quote_pending", "quote_collecting", "pending_quote"].includes(
      String(status || "").toLowerCase(),
    );
  return {
    id: assignment.id,
    supplierId: assignment.supplierId,
    supplierCode: assignment.supplierCode,
    supplierName: assignment.supplierName,
    priorityIndex: assignment.priorityIndex,
    status,
    statusLabel: isQuoteDispatch ? "已询价" : purchaseWorkbenchSupplierStatusLabel(status),
    finalConfirmedPrice,
    deliveryDate: getString(reply.deliveryDate ?? reply.delivery_date),
    deliveryDays: getNumberLike(reply.deliveryDays ?? reply.delivery_days),
    quotedAt: getString(assignment.repliedAt ?? reply.quotedAt ?? reply.quoted_at),
    deadlineAt: assignment.deadlineAt,
    submittedAt: assignment.submittedAt,
    closedAt: assignment.closedAt,
    inquiryDispatched: isQuoteDispatch,
    quoteNotification: quoteNotificationFromAssignment(assignment, reply, payload, finalConfirmedPrice),
  };
}

function supplierQueueRecords(order: ProcurementPurchaseOrder): Record<string, unknown>[] {
  const payload = getRecord(order.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload) ?? {};
  const sources = [payload, erpPayload];
  const keys = [
    "candidateSuppliers",
    "candidate_suppliers",
    "suppliers",
    "supplierQueue",
    "supplier_queue",
    "acceptanceQueue",
    "acceptance_queue",
    "supplierAssignments",
    "supplier_assignments",
    "assignments",
  ];
  return sources.flatMap((source) => keys.flatMap((key) => getRecordArray(source[key])));
}

function purchaseWorkbenchSupplierTaskFromQuote(notification: BuyerQuoteNotification): PurchaseWorkbenchSupplierTask {
  const quoteResult = quoteResultFrom(notification);
  const finalConfirmedPrice = quoteResult.finalConfirmedPrice;
  return {
    id: notification.orderSupplierId,
    supplierCode: notification.supplierCode ?? undefined,
    supplierName: plainText(notification.supplierName ?? notification.supplierCode, "供应商"),
    status: notification.status ?? "quoted",
    statusLabel: "已报价",
    finalConfirmedPrice:
      typeof finalConfirmedPrice === "number" || typeof finalConfirmedPrice === "string"
        ? finalConfirmedPrice
        : null,
    deliveryDate: getString(
      quoteResult.deliveryDate ??
        quoteResult.delivery_date ??
        quoteResult.promisedDeliveryDate ??
        quoteResult.promised_delivery_date ??
        quoteResult.supplierDeliveryDate ??
        quoteResult.supplier_delivery_date ??
        quoteResult.quoteDeliveryDate ??
        quoteResult.quote_delivery_date,
    ),
    deliveryDays: getNumberLike(quoteResult.deliveryDays),
    quotedAt: notification.quotedAt ?? getString(quoteResult.quotedAt),
    deadlineAt: notification.quoteExpiresAt,
    quoteNotification: notification,
  };
}

function purchaseWorkbenchSupplierTasksFromCandidates(
  order: ProcurementPurchaseOrder,
): PurchaseWorkbenchSupplierTask[] {
  const candidates = supplierQueueRecords(order);
  const isAcceptanceQueue = order.businessStage === "purchase" || order.priceStatus === "priced";
  return candidates
    .filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    .map((item, index) => {
      const acceptanceStatus =
        item.supplierConfirmStatus ??
        item.supplier_confirm_status ??
        item.acceptanceStatus ??
        item.acceptance_status ??
        item.status;
      const hasAcceptanceQueueEvidence =
        getString(acceptanceStatus) !== null ||
        getString(
          item.acceptDeadlineAt ??
            item.accept_deadline_at ??
            item.acceptanceDeadlineAt ??
            item.acceptance_deadline_at ??
            item.replyDeadlineAt ??
            item.reply_deadline_at ??
            item.dispatchId ??
            item.dispatch_id ??
            item.purchaseOrderSupplierId ??
            item.purchase_order_supplier_id,
        ) !== null;
      const status = isAcceptanceQueue
        ? hasAcceptanceQueueEvidence
          ? normalizedAcceptanceStatus(acceptanceStatus, "pending_acceptance")
          : "queued_acceptance"
        : (getString(item.status ?? item.acceptanceStatus ?? item.acceptance_status) ?? "quote_pending");
      const hasInquiryDispatchEvidence =
        !isAcceptanceQueue &&
        getString(
          item.dispatchId ??
            item.dispatch_id ??
            item.erpDispatchId ??
            item.erp_dispatch_id ??
            item.purchaseOrderSupplierId ??
            item.purchase_order_supplier_id ??
            item.submittedAt ??
            item.submitted_at ??
            item.dispatchAt ??
            item.dispatch_at ??
            item.sentAt ??
            item.sent_at,
        ) !== null;
      return {
        id: plainText(
          item.orderSupplierId ??
            item.order_supplier_id ??
            item.dispatchId ??
            item.dispatch_id ??
            item.erpDispatchId ??
            item.erp_dispatch_id ??
            item.purchaseOrderSupplierId ??
            item.purchase_order_supplier_id ??
            item.partnerId ??
            item.partner_id ??
            item.supplierId ??
            item.supplier_id ??
            item.id,
          `candidate-${index + 1}`,
        ),
        supplierId: getString(item.supplierId ?? item.supplier_id ?? item.partnerId ?? item.partner_id ?? item.id) ?? undefined,
        supplierCode: getString(item.supplierCode ?? item.supplier_code ?? item.partnerCode ?? item.partner_code ?? item.code) ?? undefined,
        supplierName: plainText(
          item.supplierName ?? item.supplier_name ?? item.partnerName ?? item.partner_name ?? item.name,
          "候选供应商",
        ),
        priorityIndex: getNumberLike(item.priorityIndex ?? item.priority_index ?? item.rank ?? item.rankNo ?? item.rank_no) ?? index + 1,
        status,
        statusLabel: isAcceptanceQueue ? purchaseWorkbenchSupplierStatusLabel(status) : hasInquiryDispatchEvidence ? "已询价" : "待报价",
        finalConfirmedPrice: finalConfirmedPriceFromRecords([item]),
        deliveryDate: getString(item.deliveryDate ?? item.delivery_date ?? item.promisedDeliveryDate ?? item.promised_delivery_date),
        deliveryDays: getNumberLike(item.deliveryDays ?? item.delivery_days),
        deadlineAt: getString(
          item.deadlineAt ??
            item.deadline_at ??
            item.acceptDeadlineAt ??
            item.accept_deadline_at ??
            item.acceptanceDeadlineAt ??
            item.acceptance_deadline_at ??
            item.replyDeadlineAt ??
            item.reply_deadline_at ??
            item.replyDeadline ??
            item.reply_deadline,
        ),
        submittedAt: getString(item.submittedAt ?? item.submitted_at ?? item.dispatchAt ?? item.dispatch_at ?? item.sentAt ?? item.sent_at),
        closedAt: getString(
          item.closedAt ??
            item.closed_at ??
            item.acceptedAt ??
            item.accepted_at ??
            item.supplierAcceptedAt ??
            item.supplier_accepted_at ??
            item.confirmTime ??
            item.confirm_time,
        ),
        inquiryDispatched: hasInquiryDispatchEvidence,
      };
    });
}

function mergePurchaseWorkbenchSupplierTasks(
  tasks: PurchaseWorkbenchSupplierTask[],
): PurchaseWorkbenchSupplierTask[] {
  const byId = new Map<string, PurchaseWorkbenchSupplierTask>();
  const aliasToKey = new Map<string, string>();
  for (const task of tasks) {
    const aliases = [task.supplierId, task.supplierCode, task.supplierName, task.id].filter(
      (item): item is string => Boolean(item),
    );
    const matchedKey = aliases.map((alias) => aliasToKey.get(alias)).find((alias): alias is string => Boolean(alias));
    const key = matchedKey ?? aliases[0];
    const existing = byId.get(key);
    const statusSource =
      existing && purchaseWorkbenchSupplierStatusRank(existing) > purchaseWorkbenchSupplierStatusRank(task)
        ? existing
        : task;
    byId.set(key, {
      ...(existing ?? {}),
      ...task,
      finalConfirmedPrice: task.finalConfirmedPrice ?? existing?.finalConfirmedPrice,
      deliveryDate: task.deliveryDate ?? existing?.deliveryDate,
      deliveryDays: task.deliveryDays ?? existing?.deliveryDays,
      quotedAt: task.quotedAt ?? existing?.quotedAt,
      deadlineAt: task.deadlineAt ?? existing?.deadlineAt,
      submittedAt: task.submittedAt ?? existing?.submittedAt,
      closedAt: task.closedAt ?? existing?.closedAt,
      inquiryDispatched: task.inquiryDispatched ?? existing?.inquiryDispatched,
      status: statusSource.status,
      statusLabel: statusSource.statusLabel,
      quoteNotification: task.quoteNotification ?? existing?.quoteNotification ?? null,
    });
    for (const alias of aliases) {
      aliasToKey.set(alias, key);
    }
  }
  return Array.from(byId.values()).sort(
    (left, right) => (left.priorityIndex ?? 9999) - (right.priorityIndex ?? 9999),
  );
}

export function purchaseWorkbenchSupplierTasksFromOrder(
  order: ProcurementPurchaseOrder,
  quoteItems: BuyerQuoteTimelineItem[] = [],
) {
  const candidateTasks = purchaseWorkbenchSupplierTasksFromCandidates(order);
  const assignmentTasks = (order.assignments ?? []).map(purchaseWorkbenchSupplierTaskFromAssignment);
  const quoteTasks = quoteItems
    .filter((item) => buyerQuoteMatchesPurchaseOrder(item.notification, order))
    .map((item) => purchaseWorkbenchSupplierTaskFromQuote(item.notification));
  const supplierTasks = mergePurchaseWorkbenchSupplierTasks([...candidateTasks, ...assignmentTasks, ...quoteTasks]);
  const orderTotalAmount = purchaseOrderTotalAmount(order);
  if (orderTotalAmount === null) {
    return supplierTasks;
  }
  return supplierTasks.map((task) =>
    task.finalConfirmedPrice === undefined || task.finalConfirmedPrice === null || task.finalConfirmedPrice === ""
      ? { ...task, finalConfirmedPrice: orderTotalAmount }
      : task,
  );
}
