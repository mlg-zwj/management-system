import type { PurchaseWorkbenchGroup, PurchaseWorkbenchOrderNode } from "./types";
import { mergePurchaseWorkbenchGroups } from "./purchaseWorkbenchGroupModel";
import { compactDisplayText } from "./utils";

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
  const candidates = order.groups.filter((item) => pendingSplitGroupsShareIdentity(item, group));
  const preferredFamily = preferredPendingSplitSourceFamily(candidates);
  const relatedGroups = candidates.filter((item) => pendingSplitSourceFamily(item) === preferredFamily);
  return relatedGroups.length > 0 ? relatedGroups : [group];
}

export function shouldRenderPurchaseWorkbenchGroup(
  order: PurchaseWorkbenchOrderNode,
  group: PurchaseWorkbenchGroup,
) {
  if (!isPendingBuyerTaskSplitGroup(group) || !group.buyerTask?.id) {
    return true;
  }
  const relatedGroups = purchaseWorkbenchRelatedSplitGroups(order, group);
  return relatedGroups.some((item) => item.id === group.id) && relatedGroups[0]?.id === group.id;
}

export function purchaseWorkbenchRelatedDetailCount(groups: PurchaseWorkbenchGroup[]) {
  return groups.reduce((sum, item) => sum + item.details.length, 0);
}

export function purchaseWorkbenchSummaryGroups(groups: PurchaseWorkbenchGroup[]) {
  const result: PurchaseWorkbenchGroup[] = [];
  const visited = new Set<string>();
  for (const group of groups) {
    if (visited.has(group.id)) {
      continue;
    }
    if (!isPendingBuyerTaskSplitGroup(group)) {
      visited.add(group.id);
      result.push(group);
      continue;
    }
    const candidates = groups.filter((item) => pendingSplitGroupsShareIdentity(item, group));
    const preferredFamily = preferredPendingSplitSourceFamily(candidates);
    const relatedGroups = candidates.filter((item) => pendingSplitSourceFamily(item) === preferredFamily);
    candidates.forEach((item) => visited.add(item.id));
    const [first, ...rest] = relatedGroups.length > 0 ? relatedGroups : [group];
    result.push(rest.reduce((current, item) => mergePurchaseWorkbenchGroups(current, item), first));
  }
  return result;
}

function pendingSplitGroupsShareIdentity(left: PurchaseWorkbenchGroup, right: PurchaseWorkbenchGroup) {
  if (!isPendingBuyerTaskSplitGroup(left) || !isPendingBuyerTaskSplitGroup(right)) {
    return false;
  }
  if (left.buyerTask?.id && left.buyerTask.id === right.buyerTask?.id) {
    return true;
  }
  const leftKeys = pendingSplitIdentityKeys(left);
  const rightKeys = pendingSplitIdentityKeys(right);
  return leftKeys.some((key) => rightKeys.includes(key));
}

function pendingSplitIdentityKeys(group: PurchaseWorkbenchGroup) {
  const task = group.buyerTask;
  return uniqueNormalizedTexts([
    task?.requestNo,
    task?.orderNo,
    task?.requestKey,
    task?.externalRequestId,
    task?.externalOrderId,
    group.requestNo,
    group.queryOrderNo,
    group.requestKey,
    group.externalOrderId,
    group.erpOrderId,
  ]);
}

function uniqueNormalizedTexts(values: unknown[]) {
  return Array.from(
    new Set(
      values
        .map((value) => compactDisplayText(value)?.toUpperCase())
        .filter((value): value is string => Boolean(value)),
    ),
  );
}

function preferredPendingSplitSourceFamily(groups: PurchaseWorkbenchGroup[]) {
  const familyGroups = new Map<string, PurchaseWorkbenchGroup[]>();
  for (const group of groups) {
    const family = pendingSplitSourceFamily(group);
    familyGroups.set(family, [...(familyGroups.get(family) ?? []), group]);
  }
  let preferred = "";
  let preferredScore: [number, number, number] = [-1, -1, -1];
  for (const [family, items] of familyGroups.entries()) {
    const score: [number, number, number] = [
      items.length,
      purchaseWorkbenchRelatedDetailCount(items),
      pendingSplitSourceFamilyRank(family),
    ];
    if (comparePendingSplitScores(score, preferredScore) > 0) {
      preferred = family;
      preferredScore = score;
    }
  }
  return preferred || pendingSplitSourceFamily(groups[0]);
}

function comparePendingSplitScores(left: [number, number, number], right: [number, number, number]) {
  for (let index = 0; index < left.length; index += 1) {
    if (left[index] !== right[index]) {
      return left[index] - right[index];
    }
  }
  return 0;
}

function pendingSplitSourceFamily(group: PurchaseWorkbenchGroup | undefined) {
  const id = group?.id ?? "";
  if (id.startsWith("order:")) {
    return "order";
  }
  if (id.startsWith("task:")) {
    return "task";
  }
  return "other";
}

function pendingSplitSourceFamilyRank(family: string) {
  if (family === "order") {
    return 2;
  }
  if (family === "task") {
    return 1;
  }
  return 0;
}
