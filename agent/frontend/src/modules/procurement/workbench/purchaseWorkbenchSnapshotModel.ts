import type { ProcurementPurchaseOrder } from "@/lib/api";
import type {
  BuyerProcurementTaskTimelineItem,
  BuyerQuoteTimelineItem,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchSnapshot,
} from "./types";
import {
  purchaseWorkbenchGroupInboundComplete,
} from "./purchaseWorkbenchDetailModel";
import {
  aggregatePurchaseNode,
} from "./purchaseWorkbenchStatusModel";
import {
  purchaseWorkbenchMaterialTypeLabels,
} from "./purchaseWorkbenchMaterialGroupModel";
import {
  addWorkbenchLinkKeys,
  buyerTaskLinkKeys,
  hasWorkbenchLinkMatch,
  purchaseOrderDisplayLabel,
  purchaseOrderLinkKeys,
  quoteOrderFrom,
} from "./purchaseWorkbenchSourceModel";
import {
  mergePurchaseWorkbenchGroups,
} from "./purchaseWorkbenchGroupModel";
import { purchaseWorkbenchGroupsFromOrder } from "./purchaseWorkbenchOrderSourceModel";
import { purchaseWorkbenchGroupsFromTask } from "./purchaseWorkbenchTaskSourceModel";
import { purchaseWorkbenchGroupsFromQuote } from "./purchaseWorkbenchQuoteSourceModel";

export { purchaseWorkbenchGroupsFromOrder } from "./purchaseWorkbenchOrderSourceModel";
export { purchaseWorkbenchGroupsFromTask } from "./purchaseWorkbenchTaskSourceModel";
export { purchaseWorkbenchGroupsFromQuote } from "./purchaseWorkbenchQuoteSourceModel";

export function buildPurchaseWorkbenchSnapshot(input: {
  orders: ProcurementPurchaseOrder[];
  taskItems: BuyerProcurementTaskTimelineItem[];
  quoteItems: BuyerQuoteTimelineItem[];
}): PurchaseWorkbenchSnapshot {
  const groupsByKey = new Map<string, PurchaseWorkbenchGroup>();
  const hiddenInboundKeys = new Set<string>();
  const advancedLinkKeys = new Set<string>();
  for (const order of input.orders) {
    purchaseOrderLinkKeys(order).forEach((key) => advancedLinkKeys.add(key));
  }
  for (const item of input.quoteItems) {
    const order = quoteOrderFrom(item.notification);
    addWorkbenchLinkKeys(advancedLinkKeys, [
      item.notification.requestNo,
      item.notification.orderNo,
      item.notification.purchaseOrderId,
    ]);
    if (order) {
      purchaseOrderLinkKeys(order).forEach((key) => advancedLinkKeys.add(key));
    }
  }
  const addGroup = (group: PurchaseWorkbenchGroup) => {
    const key = `${group.projectLabel}:${group.orderLabel}:${group.label}`;
    if (hiddenInboundKeys.has(key)) {
      return;
    }
    if (purchaseWorkbenchGroupInboundComplete(group)) {
      hiddenInboundKeys.add(key);
      groupsByKey.delete(key);
      return;
    }
    const current = groupsByKey.get(key);
    if (!current) {
      groupsByKey.set(key, group);
    } else {
      groupsByKey.set(key, mergePurchaseWorkbenchGroups(current, group));
    }
  };
  for (const order of input.orders) {
    purchaseWorkbenchGroupsFromOrder(order).forEach(addGroup);
  }
  for (const item of input.taskItems) {
    if (hasWorkbenchLinkMatch(buyerTaskLinkKeys(item.task), advancedLinkKeys)) {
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
  const projects = new Map<string, Map<string, PurchaseWorkbenchGroup[]>>();
  for (const group of groupsByKey.values()) {
    const project = projects.get(group.projectLabel) ?? new Map<string, PurchaseWorkbenchGroup[]>();
    project.set(group.orderLabel, [...(project.get(group.orderLabel) ?? []), group]);
    projects.set(group.projectLabel, project);
  }

  const projectNodes = Array.from(projects.entries())
    .map(([projectLabel, orderMap]) => {
      const orders = Array.from(orderMap.entries())
        .map(([orderLabel, groups]) => ({
          id: `${projectLabel}:${orderLabel}`,
          label: orderLabel,
          sourceOrder: orderByLabel.get(orderLabel.trim()),
          materialTypeLabels: purchaseWorkbenchMaterialTypeLabels(groups),
          groups: groups.sort((left, right) => left.label.localeCompare(right.label, "zh-CN")),
          ...aggregatePurchaseNode(groups),
        }))
        .sort((left, right) => left.label.localeCompare(right.label, "zh-CN"));
      const allGroups = orders.flatMap((order) => order.groups);
      return {
        id: projectLabel,
        label: projectLabel,
        orders,
        ...aggregatePurchaseNode(allGroups),
      };
    })
    .sort((left, right) => left.label.localeCompare(right.label, "zh-CN"));

  return {
    projects: projectNodes,
    followupCount: projectNodes
      .flatMap((project) => project.orders)
      .filter((order) => order.groups.length > 0).length,
    groupCount: groupsByKey.size,
  };
}
