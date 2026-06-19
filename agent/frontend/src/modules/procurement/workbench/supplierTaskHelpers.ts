import type { BuyerQuoteNotification, ProcurementOrderAssignment, ProcurementPurchaseOrder } from "@/lib/api";
import type {
  BuyerQuoteTimelineItem,
  PurchaseWorkbenchStatusTone,
  PurchaseWorkbenchSupplierTask,
} from "./types";
import { getNumberLike, getRecord, getString, plainText } from "./utils";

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

function purchaseWorkbenchSupplierStatusLabel(status: string | null | undefined) {
  const normalized = String(status || "").toLowerCase();
  if (["quoted", "quote_submitted", "quote_received"].includes(normalized)) {
    return "已报价";
  }
  if (["submitted_to_erp", "quote_submitted_to_erp"].includes(normalized)) {
    return "已提交ERP";
  }
  if (["accepted", "order_accepted", "supplier_order_accepted"].includes(normalized)) {
    return "已接单";
  }
  if (["rejected", "order_rejected", "supplier_rejected"].includes(normalized)) {
    return "已拒绝";
  }
  if (["expired", "quote_expired"].includes(normalized)) {
    return "已过期";
  }
  if (["closed", "not_awarded_by_erp"].includes(normalized)) {
    return "未中标";
  }
  if (["awaiting_supplier_acceptance", "accept_pending", "published"].includes(normalized)) {
    return "待回复";
  }
  return plainText(status, "待报价");
}

export function purchaseWorkbenchSupplierTaskHasQuote(task: PurchaseWorkbenchSupplierTask) {
  return (
    task.statusLabel === "已报价" ||
    task.statusLabel === "已提交ERP" ||
    getNumberLike(task.finalConfirmedPrice) !== null ||
    Boolean(task.quoteNotification)
  );
}

export function purchaseWorkbenchSupplierTaskIsAccepted(task: PurchaseWorkbenchSupplierTask) {
  return (
    ["accepted", "order_accepted", "supplier_order_accepted"].includes(task.status.toLowerCase()) ||
    task.statusLabel === "已接单"
  );
}

function purchaseWorkbenchSupplierTaskIsRejectedOrClosed(task: PurchaseWorkbenchSupplierTask) {
  return [
    "closed",
    "not_awarded_by_erp",
    "rejected",
    "order_rejected",
    "supplier_rejected",
    "expired",
    "quote_expired",
  ].includes(task.status.toLowerCase());
}

function purchaseWorkbenchSupplierTaskIsAcceptanceCandidate(task: PurchaseWorkbenchSupplierTask) {
  if (purchaseWorkbenchSupplierTaskIsRejectedOrClosed(task)) {
    return false;
  }
  return [
    "accepted",
    "order_accepted",
    "supplier_order_accepted",
    "awaiting_supplier_acceptance",
    "accept_pending",
    "pending_acceptance",
    "published",
    "queued_acceptance",
    "acceptance_queued",
    "queued",
  ].includes(task.status.toLowerCase());
}

function purchaseWorkbenchSupplierStatusRank(task: PurchaseWorkbenchSupplierTask) {
  if (purchaseWorkbenchSupplierTaskIsAccepted(task)) {
    return 5;
  }
  if (["awaiting_supplier_acceptance", "accept_pending", "pending_acceptance", "published"].includes(task.status.toLowerCase())) {
    return 4;
  }
  if (purchaseWorkbenchSupplierTaskHasQuote(task)) {
    return 3;
  }
  if (purchaseWorkbenchSupplierTaskIsRejectedOrClosed(task)) {
    return 2;
  }
  return 1;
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
  const candidates = Array.isArray(payload.candidateSuppliers)
    ? payload.candidateSuppliers
    : Array.isArray(payload.suppliers)
      ? payload.suppliers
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
          item.supplierId ??
          item.supplier_id ??
          item.id,
        `candidate-${index + 1}`,
      ),
      supplierId: getString(item.supplierId ?? item.supplier_id ?? item.id) ?? undefined,
      supplierCode: getString(item.supplierCode ?? item.supplier_code ?? item.code) ?? undefined,
      supplierName: plainText(item.supplierName ?? item.supplier_name ?? item.name, "候选供应商"),
      priorityIndex: getNumberLike(item.priorityIndex ?? item.priority_index ?? item.rank) ?? index + 1,
      status: isAcceptanceQueue ? "queued" : "quote_pending",
      statusLabel: isAcceptanceQueue ? "排队待派" : "待报价",
      finalConfirmedPrice: null,
      deliveryDate: getString(item.deliveryDate ?? item.delivery_date),
      deliveryDays: getNumberLike(item.deliveryDays ?? item.delivery_days),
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

export function purchaseWorkbenchVisibleSupplierTasks(
  tone: PurchaseWorkbenchStatusTone,
  tasks: PurchaseWorkbenchSupplierTask[],
) {
  if (tone === "success") {
    return tasks;
  }
  if (tone === "accepting") {
    return tasks.filter(
      (task) => purchaseWorkbenchSupplierTaskIsAcceptanceCandidate(task) || task.statusLabel === "已拒绝",
    );
  }
  if (tone === "done") {
    const accepted = tasks.filter(purchaseWorkbenchSupplierTaskIsAccepted);
    return accepted.length > 0 ? accepted : tasks.filter(purchaseWorkbenchSupplierTaskHasQuote);
  }
  return tasks;
}
