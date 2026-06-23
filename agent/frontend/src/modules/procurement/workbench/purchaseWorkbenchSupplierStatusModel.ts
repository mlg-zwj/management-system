import type {
  BuyerQuoteTimelineItem,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchOrderNode,
  PurchaseWorkbenchSupplierTask,
} from "./types";
import {
  purchaseWorkbenchSupplierTasksFromOrder,
} from "./supplierTaskHelpers";
import {
  purchaseWorkbenchSupplierTaskHasQuote,
  purchaseWorkbenchSupplierTaskIsAccepted,
  purchaseWorkbenchVisibleSupplierTasks,
} from "./purchaseWorkbenchSupplierTaskStateModel";

type PurchaseWorkbenchOrderSupplierStatusView =
  | { kind: "empty" }
  | {
      kind: "ready";
      canSendInquiry: boolean;
      isAcceptanceFollowup: boolean;
      showDeliveryDetails: boolean;
      supplierTasks: PurchaseWorkbenchSupplierTask[];
      title: string;
    };

export function purchaseWorkbenchOrderGroupForSupplierTask(
  order: PurchaseWorkbenchOrderNode,
  task: PurchaseWorkbenchSupplierTask,
) {
  const group =
    order.groups.find((item) => item.orderSupplierIds?.includes(task.id)) ??
    order.groups.find((item) => item.supplierCode && item.supplierCode === task.supplierCode) ??
    order.groups.find((item) => item.supplierName && item.supplierName === task.supplierName) ??
    order.groups[0];
  if (!group) {
    return null;
  }
  const orderSupplierIds = Array.from(new Set([task.id, ...(group.orderSupplierIds ?? [])].filter(Boolean)));
  return {
    ...group,
    orderSupplierIds,
    supplierCode: task.supplierCode || group.supplierCode,
    supplierName: task.supplierName || group.supplierName,
  };
}

export function purchaseWorkbenchOrderIsAcceptanceFollowup(order: PurchaseWorkbenchOrderNode) {
  const sourceOrder = order.sourceOrder;
  const businessStage = String(sourceOrder?.businessStage ?? "").trim().toLowerCase();
  const priceStatus = String(sourceOrder?.priceStatus ?? "").trim().toLowerCase();
  const status = String(sourceOrder?.status ?? "").trim().toLowerCase();
  if (businessStage === "purchase" || priceStatus === "priced") {
    return true;
  }
  if (["accepted", "order_accepted", "supplier_order_accepted"].includes(status)) {
    return true;
  }
  return Boolean(sourceOrder?.assignments?.some((task) => purchaseWorkbenchSupplierTaskIsAccepted({
    id: task.id,
    supplierName: task.supplierName,
    status: task.status,
    statusLabel: task.status,
  })));
}

export function purchaseWorkbenchSupplierStatusTitle({
  isAcceptanceFollowup,
  statusTone,
}: {
  isAcceptanceFollowup: boolean;
  statusTone: PurchaseWorkbenchGroup["statusTone"];
}) {
  if (isAcceptanceFollowup) {
    return "接单供应商与发货明细";
  }
  if (statusTone === "accepting") {
    return "供应商接单队列";
  }
  if (statusTone === "success") {
    return "供应商报价状态";
  }
  return "供应商询价状态";
}

export function purchaseWorkbenchOrderSupplierStatusView({
  order,
  quoteItems,
}: {
  order: PurchaseWorkbenchOrderNode;
  quoteItems: BuyerQuoteTimelineItem[];
}): PurchaseWorkbenchOrderSupplierStatusView {
  if (!order.sourceOrder) {
    return { kind: "empty" };
  }
  const supplierTasks = purchaseWorkbenchVisibleSupplierTasks(
    order.statusTone,
    purchaseWorkbenchSupplierTasksFromOrder(order.sourceOrder, quoteItems),
  );
  if (supplierTasks.length === 0) {
    return { kind: "empty" };
  }
  const isAcceptanceFollowup = order.statusTone === "done" && purchaseWorkbenchOrderIsAcceptanceFollowup(order);
  return {
    isAcceptanceFollowup,
    canSendInquiry: order.statusTone === "active",
    kind: "ready",
    showDeliveryDetails: isAcceptanceFollowup,
    supplierTasks,
    title: purchaseWorkbenchSupplierStatusTitle({
      isAcceptanceFollowup,
      statusTone: order.statusTone,
    }),
  };
}

export function purchaseWorkbenchSupplierProgressSummary({
  supplierTasks,
  title,
}: {
  supplierTasks: PurchaseWorkbenchSupplierTask[];
  title: string;
}) {
  const isAcceptanceQueue = title.includes("接单");
  const doneCount = isAcceptanceQueue
    ? supplierTasks.filter(purchaseWorkbenchSupplierTaskIsAccepted).length
    : supplierTasks.filter(purchaseWorkbenchSupplierTaskHasQuote).length;
  return `${doneCount}/${supplierTasks.length} ${isAcceptanceQueue ? "已接单" : "已完成"}`;
}
