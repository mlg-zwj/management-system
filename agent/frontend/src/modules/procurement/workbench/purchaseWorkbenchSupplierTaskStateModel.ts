import type { PurchaseWorkbenchStatusTone, PurchaseWorkbenchSupplierTask } from "./types";
import { getNumberLike, plainText } from "./utils";

export function purchaseWorkbenchSupplierStatusLabel(status: string | null | undefined) {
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

export function purchaseWorkbenchSupplierStatusRank(task: PurchaseWorkbenchSupplierTask) {
  if (purchaseWorkbenchSupplierTaskIsAccepted(task)) {
    return 5;
  }
  if (
    ["awaiting_supplier_acceptance", "accept_pending", "pending_acceptance", "published"].includes(
      task.status.toLowerCase(),
    )
  ) {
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
