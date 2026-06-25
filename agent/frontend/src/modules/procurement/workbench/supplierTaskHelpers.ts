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

function buyerQuoteMatchesPurchaseOrder(notification: BuyerQuoteNotification, order: ProcurementPurchaseOrder) {
  const orderIds = [order.id, order.orderNo, order.requestNo, order.externalOrderId, order.requestKey]
    .filter((value): value is string => typeof value === "string" && value.trim().length > 0)
    .map((value) => value.trim());
  return [notification.purchaseOrderId, notification.orderNo, notification.requestNo].some(
    (value) => typeof value === "string" && orderIds.includes(value.trim()),
  );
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

function purchaseWorkbenchSupplierTaskFromAssignment(
  assignment: ProcurementOrderAssignment,
): PurchaseWorkbenchSupplierTask {
  const reply = getRecord(assignment.reply) ?? {};
  const payload = getRecord(assignment.payload) ?? {};
  return {
    id: assignment.id,
    supplierId: assignment.supplierId,
    supplierCode: assignment.supplierCode,
    supplierName: assignment.supplierName,
    priorityIndex: assignment.priorityIndex,
    status: assignment.status,
    statusLabel: purchaseWorkbenchSupplierStatusLabel(assignment.status),
    finalConfirmedPrice:
      getNumberLike(reply.finalConfirmedPrice ?? reply.final_confirmed_price) ??
      getNumberLike(payload.finalConfirmedPrice ?? payload.final_confirmed_price),
    deliveryDate: getString(reply.deliveryDate ?? reply.delivery_date),
    deliveryDays: getNumberLike(reply.deliveryDays ?? reply.delivery_days),
    quotedAt: getString(assignment.repliedAt ?? reply.quotedAt ?? reply.quoted_at),
    deadlineAt: assignment.deadlineAt,
    submittedAt: assignment.submittedAt,
    closedAt: assignment.closedAt,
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
        statusLabel: isAcceptanceQueue ? purchaseWorkbenchSupplierStatusLabel(status) : "待报价",
        finalConfirmedPrice: getNumberLike(item.finalConfirmedPrice ?? item.final_confirmed_price),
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
  return mergePurchaseWorkbenchSupplierTasks([...candidateTasks, ...assignmentTasks, ...quoteTasks]);
}
