import type { ProcurementOrderAssignment } from "@/lib/api";

import {
  detailsFrom,
  formatDateTime,
  isRecord,
  text,
} from "./supplierOrderSessionModel";
import {
  orderCanReply,
  orderCanShip,
  orderRequiresPrice,
} from "./supplierOrderActionModel";

export type SupplierOrderHomeSection = {
  key: string;
  title: string;
  hint: string;
  orders: ProcurementOrderAssignment[];
};

export type SupplierOrderMoldGroup = {
  moldNo: string;
  orders: ProcurementOrderAssignment[];
  pendingShipmentCount: number;
  exceptionCount: number;
  latestUpdatedAt: string | null;
};

const ACTIVE_ORDER_STATUSES = new Set([
  "published",
  "quote_pending",
  "pending_acceptance",
  "quoted",
  "submitted_to_erp",
  "accepted",
  "exception_reported",
  "timeout_pending_backend_decision",
  "queued",
]);

export function supplierOrderNo(order: ProcurementOrderAssignment) {
  return text(order.payload.orderNo ?? order.order?.orderNo, "未返回单号");
}

export function supplierOrderType(order: ProcurementOrderAssignment) {
  return text(order.payload.orderType ?? order.order?.orderType, "采购订单");
}

export function supplierOrderDetailCount(order: ProcurementOrderAssignment) {
  return detailsFrom(order).length;
}

export function supplierOrderRequiresPrice(order: ProcurementOrderAssignment) {
  return orderRequiresPrice(order);
}

export function canSupplierShipOrder(order: ProcurementOrderAssignment) {
  return orderCanShip(order);
}

export function canSupplierReplyOrder(order: ProcurementOrderAssignment) {
  return orderCanReply(order);
}

export function supplierOrderStatusLabel(status: string) {
  if (status === "quote_pending") {
    return "待报价";
  }
  if (status === "pending_acceptance") {
    return "待接单";
  }
  if (status === "accepted") {
    return "已接单";
  }
  if (status === "exception_reported") {
    return "异常已上报";
  }
  if (status === "quoted") {
    return "已报价待下单";
  }
  if (status === "rejected") {
    return "已拒单";
  }
  if (status === "timeout_pending_backend_decision") {
    return "超时待后端决策";
  }
  if (status === "queued") {
    return "排队中";
  }
  if (status === "closed") {
    return "已关闭";
  }
  if (status === "submitted_to_erp") {
    return "已提交";
  }
  if (status === "expired") {
    return "已过期";
  }
  if (status === "published") {
    return "待确认";
  }
  return status;
}

export function supplierOrderTimeLabel(order: ProcurementOrderAssignment) {
  const publishedAt = formatDateTime(order.publishedAt);
  if (publishedAt) {
    return `发布时间 ${publishedAt}`;
  }
  const createdAt = formatDateTime(order.order?.createdAt);
  return createdAt ? `创建时间 ${createdAt}` : null;
}

export function supplierTodoSections(
  orders: ProcurementOrderAssignment[],
): SupplierOrderHomeSection[] {
  const uniqueOrders = uniqueSupplierOrders(orders);
  const quoteOrders = uniqueOrders.filter(
    (order) => orderCanReply(order) && supplierOrderRequiresPrice(order),
  );
  const acceptanceOrders = uniqueOrders.filter(
    (order) => orderCanReply(order) && !supplierOrderRequiresPrice(order),
  );
  return [
    {
      key: "quote",
      title: "询价报价",
      hint: "填写报价并提交采购",
      orders: quoteOrders,
    },
    {
      key: "acceptance",
      title: "接单确认",
      hint: "确认是否承接订单",
      orders: acceptanceOrders,
    },
  ].filter((section) => section.orders.length > 0);
}

export function activeSupplierOrders(orders: ProcurementOrderAssignment[]) {
  return uniqueSupplierOrders(orders).filter((order) => ACTIVE_ORDER_STATUSES.has(order.status));
}

export function uniqueSupplierOrders(orders: ProcurementOrderAssignment[]) {
  const byId = new Map<string, ProcurementOrderAssignment>();
  for (const order of orders) {
    if (!order.id) {
      continue;
    }
    byId.set(order.id, order);
  }
  const byBusinessKey = new Map<string, ProcurementOrderAssignment>();
  for (const order of byId.values()) {
    const key = supplierOrderBusinessKey(order);
    const current = byBusinessKey.get(key);
    if (!current || supplierOrderPriority(order) > supplierOrderPriority(current)) {
      byBusinessKey.set(key, order);
    }
  }
  return Array.from(byBusinessKey.values());
}

function supplierOrderBusinessKey(order: ProcurementOrderAssignment) {
  const erpItem = isRecord(order.payload.erpExecutionItem)
    ? order.payload.erpExecutionItem
    : {};
  const supplier =
    order.supplierCode ??
    order.supplierName ??
    text(erpItem.supplierId, "") ??
    text(erpItem.supplierName, "");
  const groupId = order.payload.groupId ?? order.payload.splitGroupId ?? erpItem.groupId;
  if (groupId) {
    return `group:${supplier}:${groupId}`;
  }
  const orderId =
    order.payload.orderId ??
    order.payload.erpOrderId ??
    order.payload.purchaseOrderErpId ??
    erpItem.orderId;
  if (orderId) {
    return `order:${supplier}:${orderId}`;
  }
  const requestNo = order.payload.requestNo ?? erpItem.requestNo;
  return `item:${supplier}:${requestNo ?? ""}:${supplierOrderMoldNo(order)}:${supplierOrderNo(order)}`;
}

function supplierOrderPriority(order: ProcurementOrderAssignment) {
  if (order.status === "accepted" || order.status === "exception_reported") {
    return 40;
  }
  if (order.payload.requiresPrice === false) {
    return 30;
  }
  if (order.status === "quoted" || order.status === "submitted_to_erp") {
    return 20;
  }
  return 10;
}

export function supplierOrderMoldNo(order: ProcurementOrderAssignment) {
  const orderPayload = isRecord(order.order?.payload) ? order.order.payload : {};
  const direct =
    order.payload.moldNo ??
    order.payload.mold_no ??
    order.payload.moldCode ??
    orderPayload.moldNo ??
    orderPayload.mold_no ??
    orderPayload.moldCode;
  const directText = text(direct, "");
  if (directText) {
    return directText;
  }
  for (const detail of detailsFrom(order)) {
    const value = text(detail.moldNo ?? detail.mold_no ?? detail.moldCode, "");
    if (value) {
      return value;
    }
  }
  return "未标明模号";
}

export function groupSupplierOrdersByMold(
  orders: ProcurementOrderAssignment[],
  query = "",
): SupplierOrderMoldGroup[] {
  const normalizedQuery = query.trim().toLowerCase();
  const groups = new Map<string, ProcurementOrderAssignment[]>();
  for (const order of activeSupplierOrders(orders)) {
    const moldNo = supplierOrderMoldNo(order);
    const haystack = [
      moldNo,
      supplierOrderNo(order),
      supplierOrderType(order),
      order.supplierName,
      order.supplierCode,
    ]
      .join(" ")
      .toLowerCase();
    if (normalizedQuery && !haystack.includes(normalizedQuery)) {
      continue;
    }
    groups.set(moldNo, [...(groups.get(moldNo) ?? []), order]);
  }
  return [...groups.entries()]
    .map(([moldNo, groupOrders]) => ({
      moldNo,
      orders: groupOrders,
      pendingShipmentCount: groupOrders.filter(canSupplierShipOrder).length,
      exceptionCount: groupOrders.filter((order) => order.status === "exception_reported").length,
      latestUpdatedAt: latestOrderTime(groupOrders),
    }))
    .sort((left, right) => {
      const leftTime = left.latestUpdatedAt ?? "";
      const rightTime = right.latestUpdatedAt ?? "";
      return rightTime.localeCompare(leftTime) || left.moldNo.localeCompare(right.moldNo);
    });
}

function latestOrderTime(orders: ProcurementOrderAssignment[]) {
  const values = orders
    .flatMap((order) => [
      order.repliedAt,
      order.submittedAt,
      order.publishedAt,
      isRecord(order.order) ? order.order.createdAt : null,
    ])
    .filter((value): value is string => typeof value === "string" && value.trim().length > 0);
  return values.sort().at(-1) ?? null;
}
