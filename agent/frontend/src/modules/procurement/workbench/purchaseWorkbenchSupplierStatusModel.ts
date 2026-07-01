import type {
  BuyerQuoteTimelineItem,
  PurchaseWorkbenchGroup,
  PurchaseWorkbenchOrderNode,
  PurchaseWorkbenchSupplierTask,
} from "./types";
import {
  purchaseWorkbenchSupplierTasksFromOrder,
} from "./supplierTaskHelpers";
import {
  purchaseWorkbenchSupplierTaskHasQuote,
  purchaseWorkbenchSupplierTaskIsAccepted,
  purchaseWorkbenchVisibleSupplierTasks,
} from "./purchaseWorkbenchSupplierTaskStateModel";
import { compactDisplayText, getNumberLike, getRecord, getString } from "./utils";

type PurchaseWorkbenchOrderSupplierStatusView =
  | { kind: "empty"; title: string; message: string }
  | {
      kind: "ready";
      canSendInquiry: boolean;
      isAcceptanceFollowup: boolean;
      showDeliveryDetails: boolean;
      supplierTasks: PurchaseWorkbenchSupplierTask[];
      title: string;
    };

export function purchaseWorkbenchOrderGroupForSupplierTask(
  order: PurchaseWorkbenchOrderNode,
  task: PurchaseWorkbenchSupplierTask,
) {
  const group =
    order.groups.find((item) => item.orderSupplierIds?.includes(task.id)) ??
    order.groups.find((item) => item.supplierCode && item.supplierCode === task.supplierCode) ??
    order.groups.find((item) => item.supplierName && item.supplierName === task.supplierName) ??
    order.groups[0];
  if (!group) {
    return null;
  }
  const orderSupplierIds = Array.from(new Set([task.id, ...(group.orderSupplierIds ?? [])].filter(Boolean)));
  return {
    ...group,
    orderSupplierIds,
    supplierCode: task.supplierCode || group.supplierCode,
    supplierName: task.supplierName || group.supplierName,
  };
}

export function purchaseWorkbenchOrderIsAcceptanceFollowup(order: PurchaseWorkbenchOrderNode) {
  const sourceOrder = order.sourceOrder;
  const businessStage = String(sourceOrder?.businessStage ?? "").trim().toLowerCase();
  const priceStatus = String(sourceOrder?.priceStatus ?? "").trim().toLowerCase();
  const status = String(sourceOrder?.status ?? "").trim().toLowerCase();
  if (businessStage === "purchase" || priceStatus === "priced") {
    return true;
  }
  if (["accepted", "order_accepted", "supplier_order_accepted"].includes(status)) {
    return true;
  }
  return Boolean(sourceOrder?.assignments?.some((task) => purchaseWorkbenchSupplierTaskIsAccepted({
    id: task.id,
    supplierName: task.supplierName,
    status: task.status,
    statusLabel: task.status,
  })));
}

function purchaseWorkbenchOrderIsPriceApprovalPending(order: PurchaseWorkbenchOrderNode) {
  const sourceOrder = order.sourceOrder;
  const payload = getRecord(sourceOrder?.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload) ?? {};
  const erpExecutionItem = getRecord(payload.erpExecutionItem ?? erpPayload.erpExecutionItem) ?? {};
  if (
    payload.priceApprovalPending === true ||
    payload.price_approval_pending === true ||
    erpPayload.priceApprovalPending === true ||
    erpPayload.price_approval_pending === true ||
    erpExecutionItem.priceApprovalPending === true ||
    erpExecutionItem.price_approval_pending === true
  ) {
    return true;
  }
  const values = [
    sourceOrder?.businessStage,
    sourceOrder?.status,
    payload.businessStage,
    payload.status,
    erpPayload.businessStage,
    erpPayload.status,
    erpExecutionItem.stage,
    erpExecutionItem.status,
  ].map((value) => compactDisplayText(value)?.toLowerCase() ?? "");
  return values.some(
    (value) => ["price_approval", "price_approval_pending", "pending_price_approval"].includes(value),
  );
}

function priceApprovalSupplierSourceRecords(order: PurchaseWorkbenchOrderNode) {
  const sourceOrder = order.sourceOrder;
  const payload = getRecord(sourceOrder?.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload) ?? {};
  const erpExecutionItem = getRecord(payload.erpExecutionItem ?? erpPayload.erpExecutionItem) ?? {};
  const erpExecutionDetail = getRecord(payload.erpExecutionDetail ?? erpPayload.erpExecutionDetail) ?? {};
  return [
    getRecord(payload.priceApproval ?? payload.price_approval),
    getRecord(payload.priceApprovalPayload ?? payload.price_approval_payload),
    getRecord(payload.erpPriceApproval ?? payload.erp_price_approval),
    getRecord(erpPayload.priceApproval ?? erpPayload.price_approval),
    getRecord(erpPayload.priceApprovalPayload ?? erpPayload.price_approval_payload),
    getRecord(erpExecutionDetail.item),
    erpExecutionItem,
    payload,
    erpPayload,
    sourceOrder as unknown as Record<string, unknown>,
    ...(order.groups as unknown as Record<string, unknown>[]),
  ].filter((item): item is Record<string, unknown> => Boolean(getRecord(item)));
}

function selectedPriceApprovalSupplierRef(order: PurchaseWorkbenchOrderNode) {
  const records = priceApprovalSupplierSourceRecords(order);
  for (const record of records) {
    const supplierId = getString(
      record.supplierId ??
        record.supplier_id ??
        record.partnerId ??
        record.partner_id ??
        record.recommendedSupplierId ??
        record.recommended_supplier_id,
    );
    const supplierName = getString(
      record.supplierName ??
        record.supplier_name ??
        record.partnerName ??
        record.partner_name ??
        record.recommendedSupplierName ??
        record.recommended_supplier_name,
    );
    if (supplierId || supplierName) {
      return {
        deliveryDate: getString(record.deliveryDate ?? record.delivery_date ?? record.deadlineAt ?? record.deadline_at),
        finalConfirmedPrice: getNumberLike(
          record.finalConfirmedPrice ??
            record.final_confirmed_price ??
            record.totalPrice ??
            record.total_price ??
            record.totalAmount ??
            record.total_amount,
        ),
        supplierId,
        supplierName,
      };
    }
  }
  return null;
}

function taskMatchesSelectedPriceApprovalSupplier(
  task: PurchaseWorkbenchSupplierTask,
  ref: ReturnType<typeof selectedPriceApprovalSupplierRef>,
) {
  if (!ref) {
    return false;
  }
  const refId = ref.supplierId ? String(ref.supplierId).trim() : "";
  const aliases = [task.supplierId, task.supplierCode, task.id].map((value) => String(value ?? "").trim());
  if (refId && aliases.includes(refId)) {
    return true;
  }
  const refName = ref.supplierName ? String(ref.supplierName).trim() : "";
  return Boolean(refName && task.supplierName === refName);
}

function lowestQuotedSupplierTask(tasks: PurchaseWorkbenchSupplierTask[]) {
  return tasks
    .filter(purchaseWorkbenchSupplierTaskHasQuote)
    .map((task) => ({ task, price: getNumberLike(task.finalConfirmedPrice) }))
    .filter((item): item is { task: PurchaseWorkbenchSupplierTask; price: number } => item.price !== null)
    .sort((left, right) => left.price - right.price)[0]?.task ?? null;
}

function priceApprovalPendingSupplierTasks(
  order: PurchaseWorkbenchOrderNode,
  tasks: PurchaseWorkbenchSupplierTask[],
) {
  const ref = selectedPriceApprovalSupplierRef(order);
  const matched = ref ? tasks.filter((task) => taskMatchesSelectedPriceApprovalSupplier(task, ref)) : [];
  const selected = matched[0] ?? lowestQuotedSupplierTask(tasks);
  if (selected) {
    return [
      {
        ...selected,
        actionLabel: "价格审批待通过",
        quoteNotification: null,
        status: selected.status || "quoted",
        statusLabel: purchaseWorkbenchSupplierTaskHasQuote(selected) ? "已报价" : selected.statusLabel,
      },
    ];
  }
  if (ref?.supplierName || ref?.supplierId) {
    return [
      {
        actionLabel: "价格审批待通过",
        deliveryDate: ref.deliveryDate,
        finalConfirmedPrice: ref.finalConfirmedPrice,
        id: `price-approval:${ref.supplierId ?? ref.supplierName}`,
        quoteNotification: null,
        status: "quoted",
        statusLabel: "已报价",
        supplierId: ref.supplierId ?? undefined,
        supplierName: ref.supplierName ?? String(ref.supplierId),
      },
    ];
  }
  return [];
}

export function purchaseWorkbenchSupplierStatusTitle({
  isAcceptanceFollowup,
  statusTone,
}: {
  isAcceptanceFollowup: boolean;
  statusTone: PurchaseWorkbenchGroup["statusTone"];
}) {
  if (isAcceptanceFollowup) {
    return "接单供应商与发货明细";
  }
  if (statusTone === "accepting") {
    return "供应商接单队列";
  }
  if (statusTone === "success") {
    return "供应商报价状态";
  }
  return "供应商询价状态";
}

export function purchaseWorkbenchOrderSupplierStatusView({
  order,
  quoteItems,
}: {
  order: PurchaseWorkbenchOrderNode;
  quoteItems: BuyerQuoteTimelineItem[];
}): PurchaseWorkbenchOrderSupplierStatusView {
  if (!order.sourceOrder) {
    return emptySupplierStatusView(order);
  }
  const rawSupplierTasks = purchaseWorkbenchSupplierTasksFromOrder(order.sourceOrder, quoteItems);
  if (purchaseWorkbenchOrderIsPriceApprovalPending(order)) {
    const supplierTasks = priceApprovalPendingSupplierTasks(order, rawSupplierTasks);
    if (supplierTasks.length === 0) {
      return emptySupplierStatusView(order);
    }
    return {
      isAcceptanceFollowup: false,
      canSendInquiry: false,
      kind: "ready",
      showDeliveryDetails: false,
      supplierTasks,
      title: "供应商报价状态",
    };
  }
  const supplierTasks = purchaseWorkbenchVisibleSupplierTasks(order.statusTone, rawSupplierTasks);
  if (supplierTasks.length === 0) {
    return emptySupplierStatusView(order);
  }
  const isAcceptanceFollowup = order.statusTone === "done" && purchaseWorkbenchOrderIsAcceptanceFollowup(order);
  return {
    isAcceptanceFollowup,
    canSendInquiry: order.statusTone === "active",
    kind: "ready",
    showDeliveryDetails: isAcceptanceFollowup,
    supplierTasks,
    title: purchaseWorkbenchSupplierStatusTitle({
      isAcceptanceFollowup,
      statusTone: order.statusTone,
    }),
  };
}

function emptySupplierStatusView(order: PurchaseWorkbenchOrderNode): PurchaseWorkbenchOrderSupplierStatusView {
  if (order.statusTone === "accepting") {
    return {
      kind: "empty",
      title: "供应商接单队列",
      message: "当前采购订单还没有返回供应商接单队列，请刷新订单中心或等待 ERP 同步供应商分配。",
    };
  }
  return {
    kind: "empty",
    title: "供应商询价状态",
    message: "当前订单暂未形成供应商协同队列，请刷新订单中心或等待 ERP 同步。",
  };
}

export function purchaseWorkbenchSupplierProgressSummary({
  supplierTasks,
  title,
}: {
  supplierTasks: PurchaseWorkbenchSupplierTask[];
  title: string;
}) {
  const isAcceptanceQueue = title.includes("接单");
  const doneCount = isAcceptanceQueue
    ? supplierTasks.filter(purchaseWorkbenchSupplierTaskIsAccepted).length
    : supplierTasks.filter(purchaseWorkbenchSupplierTaskHasQuote).length;
  return `${doneCount}/${supplierTasks.length} ${isAcceptanceQueue ? "已接单" : "已完成"}`;
}
