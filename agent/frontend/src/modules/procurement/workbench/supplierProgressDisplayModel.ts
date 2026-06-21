import type { BuyerQuoteNotification } from "@/lib/api";
import type { PurchaseWorkbenchSupplierTask } from "./types";
import { purchaseWorkbenchSupplierTaskIsAccepted } from "./purchaseWorkbenchSupplierTaskStateModel";
import { purchaseWorkbenchSupplierProgressSummary } from "./purchaseWorkbenchSupplierStatusModel";
import { formatDateTime, formatNumber } from "./utils";

type SupplierProgressAction =
  | { kind: "accepted"; canFollowup: boolean; canReportException: boolean }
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
  task,
}: {
  canFollowup: boolean;
  canReportException: boolean;
  task: PurchaseWorkbenchSupplierTask;
}) {
  return {
    action: supplierProgressAction({ canFollowup, canReportException, task }),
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
  task,
}: {
  canFollowup: boolean;
  canReportException: boolean;
  task: PurchaseWorkbenchSupplierTask;
}): SupplierProgressAction {
  if ((canFollowup || canReportException) && purchaseWorkbenchSupplierTaskIsAccepted(task)) {
    return { kind: "accepted", canFollowup, canReportException };
  }
  if (task.quoteNotification) {
    return { kind: "quote", notification: task.quoteNotification };
  }
  return { kind: "none" };
}
