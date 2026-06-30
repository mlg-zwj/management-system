import type { BuyerQuoteNotification } from "@/lib/api";
import type { PurchaseWorkbenchSupplierTask } from "./types";
import { purchaseWorkbenchSupplierTaskIsAccepted } from "./purchaseWorkbenchSupplierTaskStateModel";
import { purchaseWorkbenchSupplierProgressSummary } from "./purchaseWorkbenchSupplierStatusModel";
import { formatDateTime, formatNumber } from "./utils";

type SupplierProgressAction =
  | { kind: "accepted"; canFollowup: boolean; canReportException: boolean }
  | { kind: "inquired" }
  | { kind: "inquiry" }
  | { kind: "label"; label: string }
  | { kind: "quote"; notification: BuyerQuoteNotification }
  | { kind: "none" };

export function supplierProgressHeaderSummary({
  supplierTasks,
  title,
}: {
  supplierTasks: PurchaseWorkbenchSupplierTask[];
  title: string;
}) {
  return purchaseWorkbenchSupplierProgressSummary({ supplierTasks, title });
}

export function supplierProgressRowView({
  canFollowup,
  canReportException,
  canSendInquiry,
  task,
}: {
  canFollowup: boolean;
  canReportException: boolean;
  canSendInquiry: boolean;
  task: PurchaseWorkbenchSupplierTask;
}) {
  return {
    action: supplierProgressAction({ canFollowup, canReportException, canSendInquiry, task }),
    deliveryLabel: supplierProgressDeliveryLabel(task),
    priceLabel: formatNumber(task.finalConfirmedPrice),
    replyLabel: task.quotedAt
      ? `报价 ${formatDateTime(task.quotedAt)}`
      : task.deadlineAt
        ? `截止 ${formatDateTime(task.deadlineAt)}`
        : "-",
    supplierMeta:
      [task.supplierCode, task.priorityIndex ? `优先级 ${task.priorityIndex}` : ""]
        .filter(Boolean)
        .join(" / ") || "-",
  };
}

function supplierProgressDeliveryLabel(task: PurchaseWorkbenchSupplierTask) {
  if (task.deliveryDate) {
    return task.deliveryDate;
  }
  if (task.deliveryDays) {
    return `${task.deliveryDays} 天`;
  }
  if (task.submittedAt) {
    return `提交 ${formatDateTime(task.submittedAt)}`;
  }
  if (task.closedAt) {
    return `关闭 ${formatDateTime(task.closedAt)}`;
  }
  return "-";
}

function supplierProgressAction({
  canFollowup,
  canReportException,
  canSendInquiry,
  task,
}: {
  canFollowup: boolean;
  canReportException: boolean;
  canSendInquiry: boolean;
  task: PurchaseWorkbenchSupplierTask;
}): SupplierProgressAction {
  if ((canFollowup || canReportException) && purchaseWorkbenchSupplierTaskIsAccepted(task)) {
    return { kind: "accepted", canFollowup, canReportException };
  }
  const actionLabel = String(task.actionLabel ?? "").trim();
  if (actionLabel) {
    return { kind: "label", label: actionLabel };
  }
  if (task.quoteNotification) {
    return { kind: "quote", notification: task.quoteNotification };
  }
  if (canSendInquiry && task.supplierId) {
    if (supplierProgressTaskAlreadyInquired(task)) {
      return { kind: "inquired" };
    }
    return { kind: "inquiry" };
  }
  return { kind: "none" };
}

function supplierProgressTaskAlreadyInquired(task: PurchaseWorkbenchSupplierTask) {
  const status = String(task.status || "").toLowerCase();
  return (
    Boolean(task.inquiryDispatched) ||
    (["published", "quote_pending", "quote_collecting", "pending_quote"].includes(status) &&
      Boolean(task.submittedAt || task.deadlineAt || task.closedAt))
  );
}
