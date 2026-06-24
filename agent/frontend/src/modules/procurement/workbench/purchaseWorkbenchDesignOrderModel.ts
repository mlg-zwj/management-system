import type { ProcurementPurchaseOrder } from "@/lib/api";
import type { PurchaseWorkbenchGroup, PurchaseWorkbenchProjectNode } from "./types";
import { purchaseWorkbenchMaterialTypeLabels } from "./purchaseWorkbenchMaterialGroupModel";
import { aggregatePurchaseNode } from "./purchaseWorkbenchStatusModel";
import { compactDisplayText } from "./utils";

export function createPurchaseWorkbenchProjectNodes(
  groups: PurchaseWorkbenchGroup[],
  orderByLabel: Map<string, ProcurementPurchaseOrder>,
): PurchaseWorkbenchProjectNode[] {
  const projects = new Map<string, Map<string, Map<string, PurchaseWorkbenchGroup[]>>>();
  for (const group of groups) {
    const project = projects.get(group.projectLabel) ?? new Map<string, Map<string, PurchaseWorkbenchGroup[]>>();
    const designOrderLabel = purchaseWorkbenchDesignOrderLabel(group);
    const designOrder = project.get(designOrderLabel) ?? new Map<string, PurchaseWorkbenchGroup[]>();
    designOrder.set(group.orderLabel, [...(designOrder.get(group.orderLabel) ?? []), group]);
    project.set(designOrderLabel, designOrder);
    projects.set(group.projectLabel, project);
  }

  return Array.from(projects.entries())
    .map(([projectLabel, designOrderMap]) => {
      const designOrders = Array.from(designOrderMap.entries())
        .map(([designOrderLabel, orderMap]) => {
          const orders = Array.from(orderMap.entries())
            .map(([orderLabel, orderGroups]) => ({
              id: `${projectLabel}:${designOrderLabel}:${orderLabel}`,
              label: orderLabel,
              sourceOrder: orderByLabel.get(orderLabel.trim()),
              materialTypeLabels: purchaseWorkbenchMaterialTypeLabels(orderGroups),
              groups: orderGroups.sort((left, right) => left.label.localeCompare(right.label, "zh-CN")),
              ...aggregatePurchaseNode(orderGroups),
            }))
            .sort((left, right) => left.label.localeCompare(right.label, "zh-CN"));
          const allGroups = orders.flatMap((order) => order.groups);
          return {
            id: `${projectLabel}:${designOrderLabel}`,
            label: designOrderLabel,
            materialTypeLabels: purchaseWorkbenchMaterialTypeLabels(allGroups),
            orders,
            ...aggregatePurchaseNode(allGroups),
          };
        })
        .sort((left, right) => left.label.localeCompare(right.label, "zh-CN"));
      const allGroups = designOrders.flatMap((designOrder) =>
        designOrder.orders.flatMap((order) => order.groups),
      );
      return {
        id: projectLabel,
        label: projectLabel,
        designOrders,
        ...aggregatePurchaseNode(allGroups),
      };
    })
    .sort((left, right) => left.label.localeCompare(right.label, "zh-CN"));
}

function purchaseWorkbenchDesignOrderLabel(group: PurchaseWorkbenchGroup) {
  return (
    compactDisplayText(group.requestNo) ||
    (compactDisplayText(group.rawOrderLabel)?.toUpperCase().startsWith("PR")
      ? compactDisplayText(group.rawOrderLabel)
      : undefined) ||
    "未关联设计订单"
  );
}
