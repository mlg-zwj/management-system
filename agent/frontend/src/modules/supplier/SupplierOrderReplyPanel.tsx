"use client";

import { AlertTriangle, Check, Loader2, XCircle } from "lucide-react";

import type { ProcurementOrderAssignment } from "@/lib/api";

import {
  formatDateTime,
  orderDeliveryDate,
  orderStatusLabel,
  orderStatusTone,
  orderTaskHint,
  text,
} from "./supplierOrderSessionModel";

type SupplierOrderReplyPanelProps = {
  canReply: boolean;
  finalPrice: string;
  lineTotal: number;
  onFinalPriceChange: (value: string) => void;
  onPromisedDeliveryDateChange: (value: string) => void;
  onRemarkChange: (value: string) => void;
  onSubmitReply: (accepted: boolean) => void;
  order: ProcurementOrderAssignment;
  promisedDeliveryDate: string;
  remark: string;
  requiresPrice: boolean;
  submitting: boolean;
};

export function SupplierOrderReplyPanel({
  canReply,
  finalPrice,
  lineTotal,
  onFinalPriceChange,
  onPromisedDeliveryDateChange,
  onRemarkChange,
  onSubmitReply,
  order,
  promisedDeliveryDate,
  remark,
  requiresPrice,
  submitting,
}: SupplierOrderReplyPanelProps) {
  const statusTone = orderStatusTone(order.status);
  if (!canReply) {
    return (
      <section className="supplier-state-note" data-tone={statusTone}>
        {statusTone === "done" ? <Check size={17} /> : <AlertTriangle size={17} />}
        <div>
          <strong>{orderStatusLabel(order.status)}</strong>
          <span>{orderTaskHint(order, requiresPrice)}</span>
        </div>
      </section>
    );
  }
  const deliveryDate = orderDeliveryDate(order);
  return (
    <section className="supplier-action-section supplier-reply-section">
      <div className="supplier-section-header">
        <div>
          <h3>{requiresPrice ? "报价回复" : "接单回复"}</h3>
          <span>
            {requiresPrice
              ? "报价保存后继续等待其他供应商；采购截单或询价截止后统一比价。"
              : "接单后系统会同步确认结果，并沿用订单交期。"}
          </span>
        </div>
      </div>
      {requiresPrice ? (
        <>
          <div className="workflow-supplier-summary">
            <strong>要求交期</strong>
            <span>{formatDateTime(deliveryDate) ?? text(deliveryDate, "暂未返回")}</span>
          </div>
          <div className="workflow-inline-fields single">
            <input
              inputMode="decimal"
              placeholder={lineTotal > 0 ? `最终报价，默认 ${lineTotal}` : "最终报价"}
              disabled={!canReply}
              value={finalPrice}
              onChange={(event) => onFinalPriceChange(event.target.value)}
            />
          </div>
        </>
      ) : (
        <div className="workflow-supplier-summary">
          <strong>订单交期</strong>
          <span>{formatDateTime(deliveryDate) ?? text(deliveryDate, "暂未返回")}</span>
        </div>
      )}
      <label className="workflow-field-label" htmlFor="supplier-promised-delivery-date">
        {requiresPrice ? "可交期" : "承诺交期"}
      </label>
      <input
        id="supplier-promised-delivery-date"
        className="workflow-full-input"
        disabled={!canReply}
        type="date"
        value={promisedDeliveryDate}
        onChange={(event) => onPromisedDeliveryDateChange(event.target.value)}
      />
      <input
        className="workflow-full-input"
        placeholder="备注"
        disabled={!canReply}
        value={remark}
        onChange={(event) => onRemarkChange(event.target.value)}
      />
      <div className="workflow-actions">
        <button
          className="workflow-secondary-button"
          disabled={submitting || !canReply}
          onClick={() => onSubmitReply(false)}
          type="button"
        >
          <XCircle size={16} />
          <span>拒单</span>
        </button>
        <button
          className="workflow-primary-button"
          disabled={submitting || !canReply}
          onClick={() => onSubmitReply(true)}
          type="button"
        >
          {submitting ? <Loader2 className="spin" size={16} /> : <Check size={16} />}
          <span>{requiresPrice ? "提交报价" : "确认接单"}</span>
        </button>
      </div>
    </section>
  );
}
