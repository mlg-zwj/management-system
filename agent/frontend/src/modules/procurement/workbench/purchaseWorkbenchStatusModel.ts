import type {
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchStatusTone,
} from "./types";
import { compactDisplayText, plainText } from "./utils";

export const PURCHASE_WORKBENCH_ROUTE_STATUS_KEYS = [
  "routeStatus",
  "route_status",
  "decisionRouteStatus",
  "decision_route_status",
];

export const PURCHASE_WORKBENCH_ROUTE_REASON_KEYS = [
  "routeReason",
  "route_reason",
  "decisionReason",
  "decision_reason",
  "reason",
];

export const PURCHASE_WORKBENCH_PRICE_STATUS_KEYS = [
  "priceStatus",
  "price_status",
  "pricingStatus",
  "pricing_status",
];

export const PURCHASE_WORKBENCH_DISPATCH_QUOTE_KEYS = [
  "shouldDispatchQuote",
  "should_dispatch_quote",
  "requiresQuote",
  "requires_quote",
  "requiresPrice",
  "requires_price",
];

export const PURCHASE_WORKBENCH_STATUS_KEYS = [
  "purchaseStatusLabel",
  "purchase_status_label",
  "purchaseStatus",
  "purchase_status",
  "procurementStatusLabel",
  "procurement_status_label",
  "procurementStatus",
  "procurement_status",
  "orderStatusLabel",
  "order_status_label",
  "orderStatus",
  "order_status",
  "statusLabel",
  "status_label",
  "status",
];

export const PURCHASE_WORKBENCH_EXPLICIT_STATUS_KEYS = PURCHASE_WORKBENCH_STATUS_KEYS.filter(
  (key) => !["status", "status_label", "statusLabel"].includes(key),
);

function getBooleanLike(value: unknown): boolean | null {
  if (typeof value === "boolean") {
    return value;
  }
  if (typeof value !== "string") {
    return null;
  }
  const normalized = value.trim().toLowerCase();
  if (["true", "1", "yes", "y"].includes(normalized)) {
    return true;
  }
  if (["false", "0", "no", "n"].includes(normalized)) {
    return false;
  }
  return null;
}

function firstWorkbenchText(records: Array<Record<string, unknown> | null | undefined>, keys: string[]) {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const text = compactDisplayText(record[key]);
      if (text) {
        return text;
      }
    }
  }
  return undefined;
}

function firstWorkbenchBoolean(records: Array<Record<string, unknown> | null | undefined>, keys: string[]) {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const value = getBooleanLike(record[key]);
      if (value !== null) {
        return value;
      }
    }
  }
  return null;
}

export function purchaseStatusFromRaw(
  status: unknown,
  options: {
    businessStage?: unknown;
    priceStatus?: unknown;
    assignmentStatuses?: string[];
  } = {},
): { label: string; tone: PurchaseWorkbenchStatusTone } {
  const normalized = compactDisplayText(status)?.toLowerCase() ?? "";
  const stage = compactDisplayText(options.businessStage)?.toLowerCase() ?? "";
  const priceStatus = compactDisplayText(options.priceStatus)?.toLowerCase() ?? "";
  const assignmentStatuses = options.assignmentStatuses ?? [];
  const hasAssignmentStatus = (targets: string[]) =>
    assignmentStatuses.some((item) => targets.includes(item.toLowerCase()));
  const pendingSplitStatuses = [
    "pending_split",
    "split_pending",
    "pending_receive_site",
    "split_grouped",
    "pending",
    "draft",
    "created",
  ];
  const acceptedStatuses = ["accepted", "order_accepted", "supplier_order_accepted", "已接单", "接单"];
  const waitingAcceptanceStatuses = [
    "awaiting_supplier_acceptance",
    "supplier_acceptance_published",
    "accept_pending",
    "pending_acceptance",
    "pending_supplier_acceptance",
    "awaiting_acceptance",
    "waiting_supplier_acceptance",
    "order_pending_acceptance",
    "已下单",
    "待接单",
    "待供应商接单",
    "待供应商确认",
    "待确认接单",
  ];
  const completedStatuses = ["submitted_to_erp", "quote_submitted_to_erp", "closed", "completed", "done"];
  const backendDecisionStatuses = [
    "no_supplier_accepted",
    "quote_rejected_pending_backend_decision",
    "supplier_rejected_pending_backend_decision",
    "supplier_timeout_pending_backend_decision",
  ];
  const hasWaitingAcceptanceAssignment = hasAssignmentStatus([
    "published",
    "accept_pending",
    "awaiting_supplier_acceptance",
    "pending_acceptance",
  ]);

  if (
    acceptedStatuses.includes(normalized) ||
    completedStatuses.includes(normalized) ||
    hasAssignmentStatus(["accepted", "order_accepted", "supplier_order_accepted", "submitted_to_erp"])
  ) {
    return { label: "跟单中", tone: "done" };
  }
  if (
    waitingAcceptanceStatuses.includes(normalized) ||
    (stage === "purchase" &&
      (hasWaitingAcceptanceAssignment ||
        !["rejected", "order_rejected", "supplier_rejected", ...backendDecisionStatuses].includes(normalized)))
  ) {
    return { label: "待接单", tone: "accepting" };
  }
  if (
    [
      "quoted",
      "quote_collected",
      "awaiting_backend_order",
      "quote_rejected_pending_backend_decision",
      "supplier_rejected_pending_backend_decision",
      "supplier_timeout_pending_backend_decision",
      "no_supplier_accepted",
      "awaiting_supplier_acceptance",
    ].includes(normalized) ||
    hasAssignmentStatus(["quoted"])
  ) {
    return { label: "待下单", tone: "success" };
  }
  if (pendingSplitStatuses.includes(normalized)) {
    return { label: "待拆单", tone: "pending" };
  }
  if (
    ["quote_collecting", "published", "awaiting_quote", "inquiry_sent"].includes(normalized) ||
    priceStatus === "requires_quote" ||
    hasAssignmentStatus(["published"])
  ) {
    return { label: "待询价", tone: "active" };
  }
  if (!normalized) {
    return { label: "待拆单", tone: "pending" };
  }
  return { label: plainText(status, "待拆单"), tone: "muted" };
}

export function purchaseWorkbenchRouteStatusLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  tone: PurchaseWorkbenchStatusTone,
) {
  const status = firstWorkbenchText(records, PURCHASE_WORKBENCH_ROUTE_STATUS_KEYS)?.toLowerCase();
  const priceStatus = firstWorkbenchText(records, PURCHASE_WORKBENCH_PRICE_STATUS_KEYS)?.toLowerCase();
  const shouldDispatchQuote = firstWorkbenchBoolean(records, PURCHASE_WORKBENCH_DISPATCH_QUOTE_KEYS);
  if (
    shouldDispatchQuote === false ||
    status === "direct_award" ||
    status === "priced_ready" ||
    priceStatus === "priced"
  ) {
    return "已有价，可直采";
  }
  if (
    shouldDispatchQuote === true ||
    status === "inquiry_required" ||
    status === "quote_required" ||
    priceStatus === "requires_quote"
  ) {
    return "需询价";
  }
  if (status === "preview_error") {
    return "路由预览失败";
  }
  if (tone === "pending") {
    return "确认拆单后判定";
  }
  if (tone === "active") {
    return "询价中";
  }
  if (tone === "success") {
    return "待采购决策";
  }
  if (tone === "accepting") {
    return "待供应商接单";
  }
  if (tone === "done") {
    return "跟单中";
  }
  return undefined;
}

export function purchaseWorkbenchPriceStatusLabel(records: Array<Record<string, unknown> | null | undefined>) {
  const priceStatus = firstWorkbenchText(records, PURCHASE_WORKBENCH_PRICE_STATUS_KEYS)?.toLowerCase();
  if (!priceStatus) {
    return undefined;
  }
  if (["priced", "has_price", "price_ready"].includes(priceStatus)) {
    return "已有价格";
  }
  if (["requires_quote", "quote_required", "unpriced", "missing_price"].includes(priceStatus)) {
    return "需要报价";
  }
  return firstWorkbenchText(records, PURCHASE_WORKBENCH_PRICE_STATUS_KEYS);
}

export function purchaseWorkbenchNextStepLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  tone: PurchaseWorkbenchStatusTone,
) {
  const routeLabel = purchaseWorkbenchRouteStatusLabel(records, tone);
  if (tone === "pending") {
    if (routeLabel === "已有价，可直采") {
      return "确认拆单后直接确认采购，并派给供应商接单";
    }
    if (routeLabel === "需询价") {
      return "确认拆单后发布询价，进入报价跟进";
    }
    return "确认拆单后提交 ERP，再按有价/无价规则进入直采或询价";
  }
  if (tone === "active") {
    return "等待供应商报价，到期或截单后提交 ERP 比价";
  }
  if (tone === "success") {
    return "报价或接单结果待采购确认，随后生成采购订单";
  }
  if (tone === "accepting") {
    return "等待供应商接单，接单后再跟进发货、到货和入库";
  }
  if (tone === "done") {
    return "关注供应商接单、发货、到货和入库";
  }
  return "等待采购流程同步下一步";
}

function normalizedProcurementStatusLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  fallbackStatusLabel?: string,
) {
  const rawStatus = firstWorkbenchText(records, PURCHASE_WORKBENCH_STATUS_KEYS);
  return rawStatus ? purchaseStatusFromRaw(rawStatus).label : fallbackStatusLabel ?? "待确认";
}

export function purchaseWorkbenchDetailStatusLabel(
  detail: Record<string, unknown>,
  sourceRecords: Array<Record<string, unknown> | null | undefined>,
  fallbackStatusLabel?: string,
) {
  const explicitDetailStatus = firstWorkbenchText([detail], PURCHASE_WORKBENCH_EXPLICIT_STATUS_KEYS);
  if (explicitDetailStatus) {
    return purchaseStatusFromRaw(explicitDetailStatus).label;
  }
  return normalizedProcurementStatusLabel(sourceRecords, fallbackStatusLabel);
}

export function purchaseProgressLabel(completedCount: number, totalCount: number) {
  return `发货进度 ${completedCount}/${totalCount}件`;
}

export function purchaseStatusRank(tone: PurchaseWorkbenchStatusTone) {
  return { muted: 0, pending: 1, active: 2, success: 3, accepting: 4, done: 5 }[tone];
}

export function aggregatePurchaseStatus(groups: PurchaseWorkbenchGroup[]) {
  if (groups.length === 0) {
    return { label: "暂无状态", tone: "muted" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "pending")) {
    return { label: "待拆单", tone: "pending" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "active")) {
    return { label: "待询价", tone: "active" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "success")) {
    return { label: "待下单", tone: "success" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "accepting")) {
    return { label: "待接单", tone: "accepting" as PurchaseWorkbenchStatusTone };
  }
  if (groups.every((group) => group.statusTone === "done")) {
    return { label: "跟单中", tone: "done" as PurchaseWorkbenchStatusTone };
  }
  const fallback = groups.reduce(
    (best, group) => (purchaseStatusRank(group.statusTone) > purchaseStatusRank(best.statusTone) ? group : best),
    groups[0],
  );
  return { label: fallback.statusLabel, tone: fallback.statusTone };
}

export function aggregatePurchaseNode(groups: PurchaseWorkbenchGroup[]) {
  const totalCount = groups.reduce((sum, group) => sum + group.totalCount, 0);
  const completedCount = groups.reduce((sum, group) => sum + group.completedCount, 0);
  const progressPercent = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
  const status = aggregatePurchaseStatus(groups);
  return {
    completedCount,
    totalCount,
    progressPercent,
    progressLabel: purchaseProgressLabel(completedCount, totalCount),
    statusLabel: status.label,
    statusTone: status.tone,
  };
}
