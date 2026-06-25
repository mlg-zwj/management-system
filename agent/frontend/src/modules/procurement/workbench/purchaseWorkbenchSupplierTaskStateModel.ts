import type { PurchaseWorkbenchStatusTone, PurchaseWorkbenchSupplierTask } from "./types";
import { getNumberLike, plainText } from "./utils";

const ACCEPTED_STATUSES = ["accepted", "order_accepted", "supplier_order_accepted"];
const SHIPMENT_CREATED_STATUSES = ["delivery_created", "supplier_delivery_created", "shipment_created"];
const SHIPPING_STATUSES = ["shipping", "delivering", "arrival_pending"];
const FOLLOWUP_STATUSES = [...ACCEPTED_STATUSES, ...SHIPMENT_CREATED_STATUSES, ...SHIPPING_STATUSES];
const WAITING_ACCEPTANCE_STATUSES = ["awaiting_supplier_acceptance", "accept_pending", "pending_acceptance", "published"];

export function purchaseWorkbenchSupplierStatusLabel(status: string | null | undefined) {
  const normalized = String(status || "").toLowerCase();
  if (["quoted", "quote_submitted", "quote_received"].includes(normalized)) {
    return "已报价";
  }
  if (["submitted_to_erp", "quote_submitted_to_erp"].includes(normalized)) {
    return "已提交";
  }
  if (ACCEPTED_STATUSES.includes(normalized)) {
    return "已接单";
  }
  if (SHIPMENT_CREATED_STATUSES.includes(normalized)) {
    return "已发货";
  }
  if (SHIPPING_STATUSES.includes(normalized)) {
    return "发货中";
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
  if (["awaiting_supplier_acceptance", "accept_pending", "pending_acceptance", "published"].includes(normalized)) {
    return "待回复";
  }
  if (["queued_acceptance", "acceptance_queued", "queued"].includes(normalized)) {
    return "排队待派";
  }
  return plainText(status, "待报价");
}

export function purchaseWorkbenchSupplierTaskHasQuote(task: PurchaseWorkbenchSupplierTask) {
  return (
    task.statusLabel === "已报价" ||
    task.statusLabel === "已提交" ||
    getNumberLike(task.finalConfirmedPrice) !== null ||
    Boolean(task.quoteNotification)
  );
}

export function purchaseWorkbenchSupplierTaskIsAccepted(task: PurchaseWorkbenchSupplierTask) {
  return FOLLOWUP_STATUSES.includes(task.status.toLowerCase()) || task.statusLabel === "已接单";
}

export function purchaseWorkbenchSupplierTaskIsRejectedOrClosed(task: PurchaseWorkbenchSupplierTask) {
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

export function purchaseWorkbenchSupplierTaskIsAcceptanceCandidate(task: PurchaseWorkbenchSupplierTask) {
  if (purchaseWorkbenchSupplierTaskIsRejectedOrClosed(task)) {
    return false;
  }
  return [
    ...FOLLOWUP_STATUSES,
    ...WAITING_ACCEPTANCE_STATUSES,
    "queued_acceptance",
    "acceptance_queued",
    "queued",
  ].includes(task.status.toLowerCase());
}

export function purchaseWorkbenchSupplierStatusRank(task: PurchaseWorkbenchSupplierTask) {
  if (purchaseWorkbenchSupplierTaskIsAccepted(task)) {
    return 5;
  }
  if (WAITING_ACCEPTANCE_STATUSES.includes(task.status.toLowerCase())) {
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
