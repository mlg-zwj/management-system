import type { PurchaseWorkbenchGroup, PurchaseWorkbenchOrderNode } from "./types";

export function isPendingBuyerTaskSplitGroup(group: PurchaseWorkbenchGroup) {
  return group.statusTone === "pending" && Boolean(group.buyerTask?.id);
}

export function isBuyerTaskWorkbenchGroup(group: PurchaseWorkbenchGroup) {
  return Boolean(group.buyerTask?.id);
}

export function purchaseWorkbenchRelatedSplitGroups(
  order: PurchaseWorkbenchOrderNode,
  group: PurchaseWorkbenchGroup,
) {
  if (!isPendingBuyerTaskSplitGroup(group) || !group.buyerTask?.id) {
    return [group];
  }
  const relatedGroups = order.groups.filter(
    (item) => item.statusTone === "pending" && item.buyerTask?.id === group.buyerTask?.id,
  );
  return relatedGroups.length > 0 ? relatedGroups : [group];
}

export function shouldRenderPurchaseWorkbenchGroup(
  order: PurchaseWorkbenchOrderNode,
  group: PurchaseWorkbenchGroup,
) {
  if (!isPendingBuyerTaskSplitGroup(group) || !group.buyerTask?.id) {
    return true;
  }
  return purchaseWorkbenchRelatedSplitGroups(order, group)[0]?.id === group.id;
}

export function purchaseWorkbenchRelatedDetailCount(groups: PurchaseWorkbenchGroup[]) {
  return groups.reduce((sum, item) => sum + item.details.length, 0);
}
