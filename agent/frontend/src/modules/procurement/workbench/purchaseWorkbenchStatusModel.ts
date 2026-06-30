import type {
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchStatusTone,
} from "./types";
import { purchaseProgressLabel } from "./purchaseWorkbenchProgressLabelModel";
import { compactDisplayText, plainText } from "./utils";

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
  const acceptedStatuses = [
    "accepted",
    "order_accepted",
    "supplier_order_accepted",
    "delivery_created",
    "supplier_delivery_created",
    "shipment_created",
    "shipping",
    "delivering",
    "arrival_pending",
    "已接单",
    "接单",
  ];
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
  const priceApprovalStatuses = [
    "price_approval",
    "price_approval_pending",
    "pending_price_approval",
  ];

  if (
    stage === "price_approval" ||
    priceApprovalStatuses.includes(normalized) ||
    priceApprovalStatuses.includes(priceStatus)
  ) {
    return { label: "待审批", tone: "active" };
  }

  if (
    ["quote_replied", "quote_submitted", "quoted", "submitted_to_erp", "quote_submitted_to_erp"].includes(
      normalized,
    ) ||
    priceStatus === "quote_replied"
  ) {
    return { label: "待提交价格审批", tone: "active" };
  }
  if (
    ["quote_pending", "quote_collecting", "published", "awaiting_quote", "inquiry_sent", "requires_quote"].includes(
      normalized,
    ) ||
    ["requires_quote", "quote_pending", "unpriced"].includes(priceStatus) ||
    hasAssignmentStatus(["published", "quote_pending"])
  ) {
    return { label: "待询价", tone: "active" };
  }

  if (
    acceptedStatuses.includes(normalized) ||
    completedStatuses.includes(normalized) ||
    hasAssignmentStatus([
      "accepted",
      "order_accepted",
      "supplier_order_accepted",
      "submitted_to_erp",
      "delivery_created",
      "supplier_delivery_created",
      "shipment_created",
      "shipping",
      "delivering",
      "arrival_pending",
    ])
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
      "pending_order",
      "pending_decision",
      "decision_pending",
      "route_failed",
      "route_partially_failed",
      "awaiting_backend_order",
      "quote_rejected_pending_backend_decision",
      "supplier_rejected_pending_backend_decision",
      "supplier_timeout_pending_backend_decision",
      "no_supplier_accepted",
      "awaiting_supplier_acceptance",
      "待决策",
      "待下单",
    ].includes(normalized)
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
    const activeGroups = groups.filter((group) => group.statusTone === "active");
    const approvalGroup = activeGroups.find((group) => group.statusLabel === "待审批");
    if (approvalGroup) {
      return { label: approvalGroup.statusLabel, tone: "active" as PurchaseWorkbenchStatusTone };
    }
    const submitApprovalGroup = activeGroups.find((group) => group.statusLabel === "待提交价格审批");
    if (submitApprovalGroup) {
      return { label: submitApprovalGroup.statusLabel, tone: "active" as PurchaseWorkbenchStatusTone };
    }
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
    progressLabel: purchaseProgressLabel(completedCount, totalCount, status.tone),
    statusLabel: status.label,
    statusTone: status.tone,
  };
}
