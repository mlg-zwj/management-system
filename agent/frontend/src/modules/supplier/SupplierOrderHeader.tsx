"use client";

import { ClipboardList, Clock, FileText, Truck } from "lucide-react";

import type { ProcurementOrderAssignment } from "@/lib/api";

import {
  candidateSuppliersFrom,
  formatDateTime,
  formatNumber,
  isEmpty,
  isRecord,
  orderDeliveryDate,
  orderNo,
  orderStatusLabel,
  orderTaskHint,
  orderTaskTitle,
  text,
} from "./supplierOrderSessionModel";

function orderInfoRows(
  order: ProcurementOrderAssignment,
  detailCount: number,
): Array<{ label: string; value: unknown; icon: typeof ClipboardList; accent?: boolean }> {
  const orderPayload = isRecord(order.order?.payload) ? order.order.payload : {};
  const sourceFile = isRecord(orderPayload.sourceFile) ? orderPayload.sourceFile : {};
  const candidateSuppliers = candidateSuppliersFrom(order);
  const requiresPrice = order.payload.requiresPrice !== false;
  const deliveryDate = orderDeliveryDate(order);
  const rows: Array<{ label: string; value: unknown; icon: typeof ClipboardList; accent?: boolean }> = [
    { label: "当前供应商", value: `${order.supplierCode} / ${order.supplierName}`, icon: Truck },
    { label: "来源申请", value: order.payload.requestNo ?? order.order?.requestNo, icon: FileText },
    {
      label: "总价",
      value: formatNumber(order.payload.totalPrice ?? orderPayload.totalPrice),
      icon: ClipboardList,
      accent: true,
    },
    {
      label: "截止时间",
      value: formatDateTime(order.deadlineAt ?? orderPayload.quoteExpiresAt),
      icon: Clock,
      accent: ["published", "quote_pending", "pending_acceptance"].includes(order.status),
    },
    {
      label: requiresPrice ? "要求交期" : "订单交期",
      value: formatDateTime(deliveryDate) ?? deliveryDate,
      icon: Clock,
      accent: !requiresPrice,
    },
    { label: "明细数", value: `${detailCount} 条`, icon: ClipboardList },
    {
      label: "候选范围",
      value: candidateSuppliers.length ? `${candidateSuppliers.length} 家供应商` : null,
      icon: Truck,
    },
    { label: "发布时间", value: formatDateTime(order.publishedAt), icon: Clock },
    { label: "源文件", value: order.order?.sourceFilename ?? sourceFile.filename, icon: FileText },
  ];
  return rows.filter((item) => !isEmpty(item.value));
}

export function SupplierOrderHeader({
  detailCount,
  order,
  requiresPrice,
  statusTone,
}: {
  detailCount: number;
  order: ProcurementOrderAssignment;
  requiresPrice: boolean;
  statusTone: string;
}) {
  return (
    <>
      <div className="supplier-order-hero" data-tone={statusTone}>
        <div className="supplier-order-hero-main">
          <div className="supplier-order-kicker">
            <ClipboardList size={17} />
            <span>{orderTaskTitle(requiresPrice)}</span>
          </div>
          <h2>{orderNo(order)}</h2>
          <p>{orderTaskHint(order, requiresPrice)}</p>
          <div className="supplier-order-tags">
            <span>{text(order.payload.orderType, "采购单")}</span>
            <span>{requiresPrice ? "需供应商报价" : "系统已带价"}</span>
            <span>优先级 {text(order.payload.supplierPriorityIndex ?? order.priorityIndex)}</span>
          </div>
        </div>
        <div className="supplier-order-status">
          <span>当前状态</span>
          <strong>{orderStatusLabel(order.status)}</strong>
        </div>
      </div>

      <div className="supplier-order-info-grid">
        {orderInfoRows(order, detailCount).map(({ accent, icon: Icon, label, value }) => (
          <div className="supplier-order-info-item" data-accent={accent ? "true" : "false"} key={label}>
            <div className="supplier-order-info-icon">
              <Icon size={16} />
            </div>
            <span>{label}</span>
            <strong>{text(value)}</strong>
          </div>
        ))}
      </div>
    </>
  );
}
