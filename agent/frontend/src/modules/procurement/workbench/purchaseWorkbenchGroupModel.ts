import type { BuyerProcurementTask } from "@/lib/api";
import type {
  PurchaseWorkbenchDetail,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchStatusTone,
} from "./types";
import {
  mergePurchaseWorkbenchGroupDetails,
  purchaseWorkbenchDetailsDeliveredTotal,
  purchaseWorkbenchDetailsTotalQuantity,
} from "./purchaseWorkbenchDetailModel";
import {
  PURCHASE_WORKBENCH_ROUTE_REASON_KEYS,
  purchaseWorkbenchNextStepLabel,
  purchaseWorkbenchPriceStatusLabel,
  purchaseWorkbenchRouteStatusLabel,
} from "./purchaseWorkbenchRouteStatusModel";
import { purchaseWorkbenchContextLines } from "./purchaseWorkbenchGroupContextModel";
import { safePurchaseWorkbenchRuleLabel } from "./purchaseWorkbenchSplitGroupLabelModel";
import { purchaseProgressLabel } from "./purchaseWorkbenchProgressLabelModel";
import { purchaseStatusRank } from "./purchaseWorkbenchStatusModel";
import {
  compactDisplayText,
  firstCompactText,
  getRecordArray,
} from "./utils";
export function uniqueCompactTexts(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
) {
  const values = new Set<string>();
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const text = compactDisplayText(record[key]);
      if (text) {
        values.add(text);
      }
    }
  }
  return Array.from(values);
}

export function firstWorkbenchText(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
) {
  return firstCompactText(records, keys) ?? undefined;
}

export function purchaseWorkbenchSupplierNames(
  records: Array<Record<string, unknown> | null | undefined>,
) {
  const names = new Set<string>();
  const addName = (record: Record<string, unknown> | null | undefined) => {
    const label = firstCompactText(
      [record],
      [
        "supplierName",
        "supplier_name",
        "recommendedSupplierName",
        "recommended_supplier_name",
        "supplierCode",
        "supplier_code",
        "partnerName",
        "partner_name",
        "partnerCode",
        "partner_code",
      ],
    );
    if (label) {
      names.add(label);
    }
  };
  for (const record of records) {
    addName(record);
    for (const key of [
      "suppliers",
      "candidateSuppliers",
      "candidate_suppliers",
      "supplierCandidates",
      "supplier_candidates",
      "assignments",
    ]) {
      getRecordArray(record?.[key]).forEach(addName);
    }
  }
  return Array.from(names);
}

export function createPurchaseWorkbenchGroup(input: {
  id: string;
  projectLabel: string;
  orderLabel: string;
  rawOrderLabel?: string | null;
  label: string;
  ruleLabel?: string | null;
  moldNo?: string | null;
  materialTypeLabel?: string | null;
  queryOrderNo?: string | null;
  requestNo?: string | null;
  requestKey?: string | null;
  externalOrderId?: string | null;
  erpOrderId?: string | null;
  erpGroupId?: string | null;
  groupNo?: string | null;
  supplierCode?: string | null;
  receiveSiteName?: string | null;
  receiveAddressSnapshot?: string | null;
  sourceOrderId?: string | null;
  deadlineLabel?: string | null;
  orderSupplierIds?: string[];
  dispatchIds?: string[];
  taskIds?: string[];
  totalCount: number;
  completedCount?: number | null;
  statusLabel: string;
  statusTone: PurchaseWorkbenchStatusTone;
  supplierName?: string | null;
  details?: PurchaseWorkbenchDetail[];
  sourceRecords?: Array<Record<string, unknown> | null | undefined>;
  buyerTask?: BuyerProcurementTask;
  buyerTaskGroupKey?: string | null;
  buyerTaskGroupName?: string | null;
}) {
  const totalCount = Math.max(0, Math.round(input.totalCount));
  const completedCount = Math.min(
    totalCount,
    Math.max(0, Math.round(input.completedCount ?? 0)),
  );
  const progressPercent = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
  const details = input.details ?? [];
  const sourceRecords = [
    ...(input.sourceRecords ?? []),
    ...(details as Array<Record<string, unknown>>),
  ];
  const candidateSupplierNames = purchaseWorkbenchSupplierNames(sourceRecords);
  const receiveSiteName =
    input.receiveSiteName ??
    firstWorkbenchText(sourceRecords, ["receiveSiteName", "receive_site_name", "warehouseName", "warehouse_name"]);
  const receiveAddressSnapshot =
    input.receiveAddressSnapshot ??
    firstWorkbenchText(sourceRecords, [
      "receiveAddressSnapshot",
      "receive_address_snapshot",
      "deliveryAddress",
      "delivery_address",
      "address",
    ]);
  const routeStatusLabel = purchaseWorkbenchRouteStatusLabel(sourceRecords, input.statusTone);
  const priceStatusLabel = purchaseWorkbenchPriceStatusLabel(sourceRecords);
  const erpGroupId =
    input.erpGroupId ??
    firstWorkbenchText(sourceRecords, [
      "groupId",
      "group_id",
      "sourceId",
      "source_id",
      "erpGroupId",
      "erp_group_id",
      "erpSplitGroupId",
      "erp_split_group_id",
      "splitGroupId",
      "split_group_id",
    ]);
  const ruleLabel = safePurchaseWorkbenchRuleLabel(input.ruleLabel, "拆单分组");
  const group: PurchaseWorkbenchGroup = {
    id: input.id,
    projectLabel: input.projectLabel,
    orderLabel: input.orderLabel,
    rawOrderLabel: input.rawOrderLabel ?? input.orderLabel,
    label: input.label,
    ruleLabel,
    moldNo: input.moldNo ?? undefined,
    materialTypeLabel: input.materialTypeLabel ?? input.label,
    completedCount,
    queryOrderNo: input.queryOrderNo ?? undefined,
    requestNo: input.requestNo ?? undefined,
    requestKey: input.requestKey ?? undefined,
    externalOrderId: input.externalOrderId ?? undefined,
    erpOrderId: input.erpOrderId ?? undefined,
    erpGroupId: erpGroupId ?? input.externalOrderId ?? undefined,
    groupNo: input.groupNo ?? undefined,
    supplierCode: input.supplierCode ?? undefined,
    receiveSiteName: receiveSiteName ?? undefined,
    receiveAddressSnapshot: receiveAddressSnapshot ?? undefined,
    sourceOrderId: input.sourceOrderId ?? undefined,
    deadlineLabel: input.deadlineLabel ?? undefined,
    orderSupplierIds: input.orderSupplierIds?.filter(Boolean),
    dispatchIds: input.dispatchIds?.filter(Boolean),
    taskIds: input.taskIds?.filter(Boolean),
    totalCount,
    progressPercent,
    progressLabel: purchaseProgressLabel(completedCount, totalCount, input.statusTone),
    statusLabel: input.statusLabel,
    statusTone: input.statusTone,
    supplierName: input.supplierName ?? undefined,
    candidateSupplierNames,
    routeStatusLabel,
    priceStatusLabel,
    routeReason: firstWorkbenchText(sourceRecords, PURCHASE_WORKBENCH_ROUTE_REASON_KEYS),
    nextStepLabel: purchaseWorkbenchNextStepLabel(sourceRecords, input.statusTone),
    buyerTask: input.buyerTask,
    buyerTaskGroupKey: input.buyerTaskGroupKey ?? undefined,
    buyerTaskGroupName: input.buyerTaskGroupName ?? undefined,
    details,
    contextLines: [],
  };
  return { ...group, contextLines: purchaseWorkbenchContextLines(group) };
}

function withMergedPurchaseWorkbenchGroupProgress(
  group: PurchaseWorkbenchGroup,
  details: PurchaseWorkbenchDetail[],
) {
  const totalQuantity = purchaseWorkbenchDetailsTotalQuantity(details);
  const shouldUseDetailLineCount = ["pending", "active", "success"].includes(group.statusTone);
  const totalCount = shouldUseDetailLineCount
    ? details.length || group.totalCount
    : totalQuantity > 0
      ? totalQuantity
      : Math.max(group.totalCount, details.length);
  const completedCount = shouldUseDetailLineCount ? 0 : Math.min(totalCount, purchaseWorkbenchDetailsDeliveredTotal(details));
  const progressPercent = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
  const nextGroup = {
    ...group,
    details,
    totalCount,
    completedCount,
    progressPercent,
    progressLabel: purchaseProgressLabel(completedCount, totalCount, group.statusTone),
  };
  return { ...nextGroup, contextLines: purchaseWorkbenchContextLines(nextGroup) };
}

export function mergePurchaseWorkbenchGroups(
  current: PurchaseWorkbenchGroup,
  incoming: PurchaseWorkbenchGroup,
) {
  const preferred =
    purchaseStatusRank(incoming.statusTone) >= purchaseStatusRank(current.statusTone) ? incoming : current;
  const details = mergePurchaseWorkbenchGroupDetails(current.details, incoming.details);
  return withMergedPurchaseWorkbenchGroupProgress(preferred, details);
}
