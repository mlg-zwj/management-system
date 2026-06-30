import type { BuyerProcurementTask, ProcurementSupplier } from "@/lib/api";
import type { BuyerTaskReceiveSiteOption } from "./types";
import { receiveSiteValueFromGroup, selectedReceiveSite } from "./receiveSiteHelpers";
import { compactDisplayText, getRecord, getRecordArray, plainText } from "./utils";

export function taskDetails(task: BuyerProcurementTask): Record<string, unknown>[] {
  return getRecordArray(task.details);
}

export function taskSuppliers(task: BuyerProcurementTask): Record<string, unknown>[] {
  return getRecordArray(task.candidateSuppliers);
}

export function procurementSupplierCandidate(supplier: ProcurementSupplier): Record<string, unknown> {
  return {
    source: "procurement_supplier_master",
    externalSupplierId: supplier.externalSupplierId ?? null,
    supplierId: supplier.externalSupplierId ?? null,
    supplierCode: supplier.supplierCode,
    supplierName: supplier.supplierName,
    authUserId: supplier.authUserId ?? null,
    supplierAuthUserId: supplier.authUserId ?? null,
    category: supplier.category ?? null,
    region: supplier.region ?? null,
    supplierRank: supplier.supplierRank ?? null,
  };
}

export function fallbackSupplierCandidates(suppliers: ProcurementSupplier[]): Record<string, unknown>[] {
  return suppliers
    .filter((supplier) => supplier.isActive && supplier.status !== "inactive")
    .map(procurementSupplierCandidate);
}

function normalizeSupplierRegion(value: unknown) {
  return typeof value === "string" ? value.trim().toLowerCase() : "";
}

export function supplierMatchesReceiveSite(
  supplier: Record<string, unknown>,
  receiveSite: BuyerTaskReceiveSiteOption,
) {
  const region = normalizeSupplierRegion(
    supplier.region ?? supplier.receiveSiteName ?? supplier.receiveAddressSnapshot,
  );
  if (!region || region === "??" || region === "-") {
    return true;
  }
  return receiveSite.aliases.some((alias) => region.includes(alias));
}

export function suppliersForReceiveSite(
  suppliers: Record<string, unknown>[],
  receiveSite: BuyerTaskReceiveSiteOption,
) {
  const matched = suppliers.filter((supplier) => supplierMatchesReceiveSite(supplier, receiveSite));
  return matched.length > 0 ? matched : suppliers;
}

export function suppliersForSplitGroup(
  task: BuyerProcurementTask,
  group: Record<string, unknown>,
  fallbackSuppliers: Record<string, unknown>[],
  receiveSite: BuyerTaskReceiveSiteOption,
) {
  const groupSuppliers = getRecordArray(group.suppliers);
  const taskCandidates = taskSuppliers(task);
  const suppliers = groupSuppliers.length > 0
    ? groupSuppliers
    : taskCandidates.length > 0
      ? taskCandidates
      : fallbackSuppliers;
  return suppliersForReceiveSite(suppliers, receiveSite);
}

export function taskSplitGroups(task: BuyerProcurementTask): Record<string, unknown>[] {
  return getRecordArray(task.splitGroups);
}

export function splitGroupAuthoritativeKey(group: Record<string, unknown>) {
  return compactDisplayText(group.groupKey ?? group.targetGroupKey ?? group.erpGroupKey ?? group.erpSplitGroupKey ?? group.erpGroupId ?? group.erpSplitGroupId ?? group.groupNo);
}

export function splitGroupKey(group: Record<string, unknown>, index: number) {
  return splitGroupAuthoritativeKey(group) || `missing-group-${index + 1}`;
}

export function splitGroupName(group: Record<string, unknown>, index: number) {
  return plainText(group.groupName ?? group.name ?? group.groupNo, "拆单分组 " + (index + 1));
}

export function splitGroupDetailCount(group: Record<string, unknown>, allDetails: Record<string, unknown>[]) {
  const groupDetails = getRecordArray(group.details);
  if (groupDetails.length > 0) return groupDetails.length;
  return Array.isArray(group.detailIndexes) ? group.detailIndexes.length : allDetails.length;
}

export function initialGroupReceiveSites(groups: Record<string, unknown>[], receiveSites: BuyerTaskReceiveSiteOption[]) {
  return Object.fromEntries(groups.map((group, index) => [splitGroupKey(group, index), receiveSiteValueFromGroup(group, receiveSites)]));
}

export function taskGroupEffectiveDetails(group: Record<string, unknown>, allDetails: Record<string, unknown>[]) {
  const indexes = Array.isArray(group.detailIndexes) ? group.detailIndexes : allDetails.map((_, index) => index);
  const groupDetails = getRecordArray(group.details);
  if (groupDetails.length > 0) return groupDetails;
  return indexes
    .map((value) => {
      const index = Number(value);
      return Number.isInteger(index) && index >= 0 && index < allDetails.length ? allDetails[index] : null;
    })
    .filter((item): item is Record<string, unknown> => Boolean(item));
}

export function buyerTaskGroupDetailsWithReceiveSite(
  group: Record<string, unknown>,
  allDetails: Record<string, unknown>[],
  receiveSiteOption: BuyerTaskReceiveSiteOption,
) {
  return taskGroupEffectiveDetails(group, allDetails).map((detail) => ({
    ...detail,
    receiveSiteId: receiveSiteOption.receiveSiteId,
    receiveSiteName: receiveSiteOption.receiveSiteName,
    receiveSiteType: receiveSiteOption.receiveSiteType,
    receiveAddressSnapshot: receiveSiteOption.receiveAddressSnapshot ?? receiveSiteOption.receiveSiteName,
  }));
}

export function buildBuyerTaskPublishGroups(
  task: BuyerProcurementTask,
  groupReceiveSites: Record<string, string>,
  receiveSiteOptions: BuyerTaskReceiveSiteOption[],
  fallbackSuppliers: Record<string, unknown>[] = [],
) {
  const details = taskDetails(task);
  return taskSplitGroups(task).map((group, groupIndex) => {
    const groupKey = splitGroupKey(group, groupIndex);
    const authoritativeGroupKey = splitGroupAuthoritativeKey(group);
    const receiveSiteOption = selectedReceiveSite(groupReceiveSites[groupKey] ?? receiveSiteValueFromGroup(group, receiveSiteOptions), receiveSiteOptions);
    const suppliers = suppliersForSplitGroup(task, group, fallbackSuppliers, receiveSiteOption);
    return {
      groupKey: authoritativeGroupKey,
      targetGroupKey: authoritativeGroupKey,
      groupName: group.groupName ?? splitGroupName(group, groupIndex),
      detailIndexes: Array.isArray(group.detailIndexes) ? group.detailIndexes : details.map((_, index) => index),
      details: buyerTaskGroupDetailsWithReceiveSite(group, details, receiveSiteOption),
      suppliers,
      receiveSiteId: receiveSiteOption.receiveSiteId,
      receiveSiteName: receiveSiteOption.receiveSiteName,
      receiveSiteType: receiveSiteOption.receiveSiteType,
      receiveAddressSnapshot: receiveSiteOption.receiveAddressSnapshot ?? receiveSiteOption.receiveSiteName,
      quoteTtlHours: task.quoteTtlHours,
      replyTimeoutMinutes: task.replyTimeoutMinutes,
    };
  });
}
