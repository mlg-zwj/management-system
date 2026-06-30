import type { ProcurementPurchaseOrder } from "@/lib/api";
import type {
  BuyerProcurementTaskTimelineItem,
  BuyerQuoteTimelineItem,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchSnapshot,
} from "./types";
import { purchaseWorkbenchGroupInboundComplete } from "./purchaseWorkbenchDetailModel";
import {
  addWorkbenchLinkKeys,
  buyerTaskLinkKeys,
  hasWorkbenchLinkMatch,
  purchaseOrderDisplayLabel,
  purchaseOrderLinkKeys,
  quoteOrderFrom,
} from "./purchaseWorkbenchSourceModel";
import { mergePurchaseWorkbenchGroups } from "./purchaseWorkbenchGroupModel";
import { createPurchaseWorkbenchProjectNodes } from "./purchaseWorkbenchDesignOrderModel";
import { purchaseWorkbenchGroupsFromOrder } from "./purchaseWorkbenchOrderSourceModel";
import { purchaseWorkbenchGroupsFromTask } from "./purchaseWorkbenchTaskSourceModel";
import { purchaseWorkbenchGroupsFromQuote } from "./purchaseWorkbenchQuoteSourceModel";

export { purchaseWorkbenchGroupsFromOrder } from "./purchaseWorkbenchOrderSourceModel";
export { purchaseWorkbenchGroupsFromTask } from "./purchaseWorkbenchTaskSourceModel";
export { purchaseWorkbenchGroupsFromQuote } from "./purchaseWorkbenchQuoteSourceModel";
export { purchaseWorkbenchMaterialTypeLabels } from "./purchaseWorkbenchMaterialGroupModel";
export { aggregatePurchaseNode } from "./purchaseWorkbenchStatusModel";

export function buildPurchaseWorkbenchSnapshot(input: {
  orders: ProcurementPurchaseOrder[];
  taskItems: BuyerProcurementTaskTimelineItem[];
  quoteItems: BuyerQuoteTimelineItem[];
  authoritativeOrderList?: boolean;
}): PurchaseWorkbenchSnapshot {
  const groupsByKey = new Map<string, PurchaseWorkbenchGroup>();
  const hiddenInboundKeys = new Set<string>();
  const taskSuppressionLinkKeys = new Set<string>();
  for (const order of input.orders) {
    if (purchaseOrderShouldHideBuyerTask(order)) {
      purchaseOrderLinkKeys(order).forEach((key) => taskSuppressionLinkKeys.add(key));
    }
  }
  for (const item of input.quoteItems) {
    const order = quoteOrderFrom(item.notification);
    addWorkbenchLinkKeys(taskSuppressionLinkKeys, [
      item.notification.requestNo,
      item.notification.orderNo,
      item.notification.purchaseOrderId,
    ]);
    if (order) {
      purchaseOrderLinkKeys(order).forEach((key) => taskSuppressionLinkKeys.add(key));
    }
  }

  const addGroup = (group: PurchaseWorkbenchGroup) => {
    const key = purchaseWorkbenchGroupMergeKey(group);
    if (hiddenInboundKeys.has(key)) {
      return;
    }
    if (purchaseWorkbenchGroupInboundComplete(group)) {
      hiddenInboundKeys.add(key);
      groupsByKey.delete(key);
      return;
    }
    const current = groupsByKey.get(key);
    groupsByKey.set(key, current ? mergePurchaseWorkbenchGroups(current, group) : group);
  };

  for (const order of input.orders) {
    purchaseWorkbenchGroupsFromOrder(order).forEach(addGroup);
  }
  for (const item of input.taskItems) {
    if (hasWorkbenchLinkMatch(buyerTaskLinkKeys(item.task), taskSuppressionLinkKeys)) {
      continue;
    }
    purchaseWorkbenchGroupsFromTask(item).forEach(addGroup);
  }
  for (const item of input.quoteItems) {
    purchaseWorkbenchGroupsFromQuote(item).forEach(addGroup);
  }

  const orderByLabel = new Map<string, ProcurementPurchaseOrder>();
  for (const order of input.orders) {
    [
      purchaseOrderDisplayLabel(order),
      order.orderNo,
      order.requestNo,
      order.externalOrderId,
      order.requestKey,
      order.id,
    ].forEach((value) => {
      if (typeof value === "string" && value.trim()) {
        orderByLabel.set(value.trim(), order);
      }
    });
  }
  const projectNodes = createPurchaseWorkbenchProjectNodes([...groupsByKey.values()], orderByLabel);

  return {
    projects: projectNodes,
    followupCount: projectNodes
      .flatMap((project) => project.designOrders)
      .filter((designOrder) => designOrder.orders.some((order) => order.groups.length > 0)).length,
    groupCount: groupsByKey.size,
  };
}

function purchaseWorkbenchGroupMergeKey(group: PurchaseWorkbenchGroup) {
  if (group.statusTone === "pending" && group.buyerTask?.id) {
    const requestKey =
      group.buyerTask.requestKey ||
      group.buyerTask.requestNo ||
      group.buyerTask.externalRequestId ||
      group.requestKey ||
      group.requestNo ||
      group.sourceOrderId ||
      group.orderLabel;
    const splitGroupKey = group.buyerTaskGroupKey || group.erpGroupId || group.groupNo || group.id;
    return ["pending-split", group.projectLabel, requestKey, splitGroupKey, group.label].join(":");
  }
  return `${group.projectLabel}:${group.orderLabel}:${group.label}`;
}

function purchaseOrderShouldHideBuyerTask(order: ProcurementPurchaseOrder) {
  const businessStage = String(order.businessStage ?? "").trim().toLowerCase();
  const status = String(order.status ?? "").trim().toLowerCase();
  const priceStatus = String(order.priceStatus ?? "").trim().toLowerCase();
  if (businessStage === "split" || status === "pending_split" || priceStatus === "pending_split") {
    return false;
  }
  return true;
}
