import type { BuyerQuoteNotification, ProcurementOrderAssignment, ProcurementPurchaseOrder } from "@/lib/api";
import type {
  BuyerQuoteTimelineItem,
  PurchaseWorkbenchSupplierTask,
} from "./types";
import { getNumberLike, getRecord, getString, plainText } from "./utils";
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
    deliveryDate: getString(quoteResult.deliveryDate),
    deliveryDays: getNumberLike(quoteResult.deliveryDays),
    quotedAt: notification.quotedAt ?? getString(quoteResult.quotedAt),
    deadlineAt: notification.quoteExpiresAt,
    quoteNotification: notification,
  };
}

function purchaseWorkbenchSupplierTasksFromCandidates(
  order: ProcurementPurchaseOrder,
): PurchaseWorkbenchSupplierTask[] {
  const payload = getRecord(order.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload) ?? {};
  const candidates = Array.isArray(payload.candidateSuppliers)
    ? payload.candidateSuppliers
    : Array.isArray(payload.suppliers)
      ? payload.suppliers
      : Array.isArray(erpPayload.candidateSuppliers)
        ? erpPayload.candidateSuppliers
        : Array.isArray(erpPayload.suppliers)
          ? erpPayload.suppliers
          : [];
  const isAcceptanceQueue = order.businessStage === "purchase" || order.priceStatus === "priced";
  return candidates
    .filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    .map((item, index) => ({
      id: plainText(
        item.orderSupplierId ??
          item.order_supplier_id ??
          item.dispatchId ??
          item.dispatch_id ??
          item.erpDispatchId ??
          item.erp_dispatch_id ??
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
      status: getString(item.status ?? item.acceptanceStatus ?? item.acceptance_status) ?? (isAcceptanceQueue ? "pending_acceptance" : "quote_pending"),
      statusLabel: isAcceptanceQueue
        ? purchaseWorkbenchSupplierStatusLabel(
            getString(item.status ?? item.acceptanceStatus ?? item.acceptance_status) ?? "pending_acceptance",
          )
        : "待报价",
      finalConfirmedPrice: null,
      deliveryDate: getString(item.deliveryDate ?? item.delivery_date),
      deliveryDays: getNumberLike(item.deliveryDays ?? item.delivery_days),
      deadlineAt: getString(
        item.deadlineAt ??
          item.deadline_at ??
          item.acceptDeadlineAt ??
          item.accept_deadline_at ??
          item.acceptanceDeadlineAt ??
          item.acceptance_deadline_at,
      ),
    }));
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
