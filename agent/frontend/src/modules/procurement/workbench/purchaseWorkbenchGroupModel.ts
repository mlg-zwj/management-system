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
import { purchaseProgressLabel, purchaseStatusRank } from "./purchaseWorkbenchStatusModel";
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

export function purchaseWorkbenchContextLines(group: PurchaseWorkbenchGroup) {
  return [
    `订单层级：${group.projectLabel} -> ${group.orderLabel} -> ${group.label}`,
    group.rawOrderLabel !== group.orderLabel ? `订单号：${group.rawOrderLabel}` : "",
    group.queryOrderNo ? `采购订单号：${group.queryOrderNo}` : "",
    group.requestNo ? `采购申请号：${group.requestNo}` : "",
    group.requestKey ? `请求Key：${group.requestKey}` : "",
    group.externalOrderId ? `外部订单ID：${group.externalOrderId}` : "",
    group.erpOrderId ? `ERP订单ID：${group.erpOrderId}` : "",
    group.groupNo ? `ERP分组号：${group.groupNo}` : "",
    group.sourceOrderId ? `Agent订单ID：${group.sourceOrderId}` : "",
    group.moldNo ? `模号：${group.moldNo}` : "",
    `物料类别：${group.materialTypeLabel}`,
    `拆单组：${group.label}`,
    `拆单规则类别：${group.ruleLabel}`,
    group.receiveSiteName ? `收货点：${group.receiveSiteName}` : "",
    group.receiveAddressSnapshot && group.receiveAddressSnapshot !== group.receiveSiteName
      ? `收货地址：${group.receiveAddressSnapshot}`
      : "",
    group.deadlineLabel ? `订单交期：${group.deadlineLabel}` : "",
    `发货进度：${group.progressLabel}`,
    `当前状态：${group.statusLabel}`,
    group.routeStatusLabel ? `ERP流向：${group.routeStatusLabel}` : "",
    group.priceStatusLabel ? `价格状态：${group.priceStatusLabel}` : "",
    group.routeReason ? `流向依据：${group.routeReason}` : "",
    `下一步：${group.nextStepLabel}`,
    group.supplierName ? `相关供应商：${group.supplierName}` : "",
    group.candidateSupplierNames?.length
      ? `候选供应商：${group.candidateSupplierNames.join("、")}`
      : "",
    group.supplierCode ? `供应商编码：${group.supplierCode}` : "",
    group.orderSupplierIds?.length ? `供应商任务ID：${group.orderSupplierIds.join("、")}` : "",
    group.dispatchIds?.length ? `ERP派发ID：${group.dispatchIds.join("、")}` : "",
    group.taskIds?.length ? `跟单任务ID：${group.taskIds.join("、")}` : "",
    group.details.length > 0 ? `明细数量：${group.details.length}` : "",
  ].filter(Boolean);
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
  const group: PurchaseWorkbenchGroup = {
    id: input.id,
    projectLabel: input.projectLabel,
    orderLabel: input.orderLabel,
    rawOrderLabel: input.rawOrderLabel ?? input.orderLabel,
    label: input.label,
    ruleLabel: input.ruleLabel ?? "未同步规则类别",
    moldNo: input.moldNo ?? undefined,
    materialTypeLabel: input.materialTypeLabel ?? input.label,
    completedCount,
    queryOrderNo: input.queryOrderNo ?? undefined,
    requestNo: input.requestNo ?? undefined,
    requestKey: input.requestKey ?? undefined,
    externalOrderId: input.externalOrderId ?? undefined,
    erpOrderId: input.erpOrderId ?? undefined,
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
    progressLabel: purchaseProgressLabel(completedCount, totalCount),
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
  const totalCount = totalQuantity > 0 ? totalQuantity : Math.max(group.totalCount, details.length);
  const completedCount = Math.min(totalCount, purchaseWorkbenchDetailsDeliveredTotal(details));
  const progressPercent = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
  const nextGroup = {
    ...group,
    details,
    totalCount,
    completedCount,
    progressPercent,
    progressLabel: purchaseProgressLabel(completedCount, totalCount),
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
