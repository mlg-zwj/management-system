import type { BuyerTaskReceiveSiteOption, PurchaseWorkbenchGroup } from "./types";
import { defaultBuyerReceiveSite, receiveSiteValueFromGroup } from "./receiveSiteHelpers";
import { safePurchaseWorkbenchRuleLabel } from "./purchaseWorkbenchSplitGroupLabelModel";
import {
  splitGroupDetailCount,
  splitGroupKey,
  splitGroupName,
  taskGroupEffectiveDetails,
} from "./splitTaskHelpers";
import { plainText } from "./utils";

export type SplitGroupExpansionMap = Record<string, boolean>;

type PublishGroup = {
  groupKey?: unknown;
  suppliers?: unknown;
};

export function rawSplitGroupKeys(groups: Record<string, unknown>[]) {
  return groups.map((group, index) => splitGroupKey(group, index)).join("|");
}

export function initialBuyerTaskExpandedGroupKeys(groups: Record<string, unknown>[]) {
  return Object.fromEntries(groups.map((group, index) => [splitGroupKey(group, index), false]));
}

export function nextBuyerTaskExpandedGroupKeys(
  current: SplitGroupExpansionMap,
  groups: Record<string, unknown>[],
) {
  const next: SplitGroupExpansionMap = {};
  for (const [index, group] of groups.entries()) {
    const key = splitGroupKey(group, index);
    next[key] = current[key] ?? false;
  }
  return next;
}

export function buyerTaskSplitGroupView({
  allDetails,
  expandedGroupKeys,
  group,
  groupReceiveSites,
  index,
  receiveSiteOptions,
}: {
  allDetails: Record<string, unknown>[];
  expandedGroupKeys: SplitGroupExpansionMap;
  group: Record<string, unknown>;
  groupReceiveSites: Record<string, string>;
  index: number;
  receiveSiteOptions: BuyerTaskReceiveSiteOption[];
}) {
  const key = splitGroupKey(group, index);
  const details = taskGroupEffectiveDetails(group, allDetails);
  return {
    currentSite: groupReceiveSites[key] ?? receiveSiteValueFromGroup(group, receiveSiteOptions),
    details,
    detailCount: details.length || splitGroupDetailCount(group, allDetails),
    isExpanded: expandedGroupKeys[key] ?? false,
    key,
    name: splitGroupName(group, index),
  };
}

export function buyerTaskSplitDetailRow(detail: Record<string, unknown>, index: number) {
  return {
    indexLabel: plainText(detail.index ?? index + 1),
    keyPart: plainText(detail.requestDetailId ?? detail.detailId ?? detail.id ?? index),
    name: plainText(detail.materialName ?? detail.partName ?? detail.name, "未命名物料"),
    quantity: plainText(detail.quantity ?? detail.remainingQuantity),
    remark: plainText(detail.remark),
    specification: plainText(detail.specification ?? detail.spec),
  };
}

export function workbenchSplitDisplayGroups(
  group: PurchaseWorkbenchGroup,
  relatedGroups: PurchaseWorkbenchGroup[],
) {
  return relatedGroups.length > 0 ? relatedGroups : [group];
}

export function workbenchSplitDisplayGroupKey(groups: PurchaseWorkbenchGroup[]) {
  return groups.map((group) => `${group.id}:${group.details.length}`).join("|");
}

export function workbenchSplitDisplayDetailCount(groups: PurchaseWorkbenchGroup[]) {
  return groups.reduce((sum, group) => sum + group.details.length, 0);
}

export function workbenchSplitActiveGroupKey(group: PurchaseWorkbenchGroup) {
  return group.buyerTaskGroupKey ?? "";
}

export function workbenchSplitGroupKey(group: PurchaseWorkbenchGroup) {
  return group.buyerTaskGroupKey ?? group.id;
}

export function initialWorkbenchSplitExpandedGroupKeys(
  groups: PurchaseWorkbenchGroup[],
  activeGroupKey: string,
) {
  return Object.fromEntries(
    groups.map((group, index) => {
      const key = workbenchSplitGroupKey(group);
      return [key, activeGroupKey ? key === activeGroupKey : index === 0];
    }),
  );
}

export function nextWorkbenchSplitExpandedGroupKeys(
  current: SplitGroupExpansionMap,
  groups: PurchaseWorkbenchGroup[],
  activeGroupKey: string,
) {
  const next: SplitGroupExpansionMap = {};
  for (const [index, group] of groups.entries()) {
    const key = workbenchSplitGroupKey(group);
    next[key] = current[key] ?? (activeGroupKey ? key === activeGroupKey : index === 0);
  }
  return next;
}

export function workbenchSplitGroupName(group: PurchaseWorkbenchGroup, index: number) {
  return (
    group.buyerTaskGroupName ??
    safePurchaseWorkbenchRuleLabel(group.ruleLabel, group.label || `拆单分组 ${index + 1}`) ??
    `拆单分组 ${index + 1}`
  );
}

export function workbenchSplitCurrentReceiveSite({
  groupKey,
  groupReceiveSites,
  rawGroups,
  receiveSiteOptions,
}: {
  groupKey: string;
  groupReceiveSites: Record<string, string>;
  rawGroups: Record<string, unknown>[];
  receiveSiteOptions: BuyerTaskReceiveSiteOption[];
}) {
  const rawGroup = rawGroups.find(
    (candidate, candidateIndex) => splitGroupKey(candidate, candidateIndex) === groupKey,
  );
  return (
    groupReceiveSites[groupKey] ??
    (rawGroup
      ? receiveSiteValueFromGroup(rawGroup, receiveSiteOptions)
      : defaultBuyerReceiveSite(receiveSiteOptions)?.value)
  );
}

export function splitPublishSupplierCount(groupKey: string, publishGroups: PublishGroup[]) {
  const publishGroup = publishGroups.find((candidate) => String(candidate.groupKey) === groupKey);
  return Array.isArray(publishGroup?.suppliers) ? publishGroup.suppliers.length : 0;
}
