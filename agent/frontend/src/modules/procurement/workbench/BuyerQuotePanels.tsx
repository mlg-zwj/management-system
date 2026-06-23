"use client";

import { ClipboardList, Eye, Loader2, Send, X, XCircle } from "lucide-react";
import type { BuyerQuoteNotification } from "@/lib/api";
import {
  buyerQuoteDetails,
  buyerQuoteLinePrices,
  buyerQuoteSummary,
  canSubmitBuyerQuote,
} from "./buyerTaskModel";
import { PurchaseDrawingPreviewButton } from "./PurchaseDrawingPreview";
import { formatDateTime, formatNumber, plainText } from "./utils";

export function BuyerQuoteNotificationPanel({
  notification,
  onOpen,
}: {
  notification: BuyerQuoteNotification;
  onOpen: (notification: BuyerQuoteNotification) => void;
}) {
  const summary = buyerQuoteSummary(notification);
  const quoteRatio =
    summary.supplierCount > 0 ? `${summary.quoteCount}/${summary.supplierCount}` : `${summary.quoteCount}`;
  return (
    <section className="buyer-quote-card">
      <div className="buyer-quote-icon">
        <ClipboardList size={17} />
      </div>
      <div className="buyer-quote-main">
        <div className="buyer-quote-title">
          <strong>{summary.supplierName}</strong>
          <span>已提交报价</span>
        </div>
        <div className="buyer-quote-meta">
          <span>{summary.orderNo}</span>
          <span>{summary.detailCount} 条明细</span>
          <span>已收 {quoteRatio} 家</span>
          <span>{formatDateTime(summary.quotedAt)}</span>
        </div>
      </div>
      <button className="workflow-secondary-button compact" type="button" onClick={() => onOpen(notification)}>
        <Eye size={16} />
        <span>查看详情</span>
      </button>
    </section>
  );
}

export function BuyerQuoteDetailDialog({
  busy,
  notification,
  onClose,
  onSubmitQuotes,
}: {
  busy: boolean;
  notification: BuyerQuoteNotification;
  onClose: () => void;
  onSubmitQuotes: (notification: BuyerQuoteNotification) => void;
}) {
  const summary = buyerQuoteSummary(notification);
  const details = buyerQuoteDetails(notification);
  const linePrices = buyerQuoteLinePrices(notification);
  const hasLinePrices = linePrices.length > 0;
  const rows = hasLinePrices ? linePrices : details;
  const quoteRatio =
    summary.supplierCount > 0 ? `${summary.quoteCount}/${summary.supplierCount}` : `${summary.quoteCount}`;

  return (
    <div className="buyer-quote-dialog-backdrop" role="presentation" onClick={onClose}>
      <div
        aria-labelledby="buyer-quote-dialog-title"
        aria-modal="true"
        className="buyer-quote-dialog"
        role="dialog"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="buyer-quote-dialog-header">
          <div>
            <span>报价详情</span>
            <h2 id="buyer-quote-dialog-title">{summary.orderNo}</h2>
          </div>
          <button aria-label="关闭" className="chat-icon-button" type="button" onClick={onClose}>
            <X size={18} />
          </button>
        </div>
        <div className="buyer-quote-dialog-summary">
          <div>
            <span>供应商</span>
            <strong>
              {summary.supplierCode ? `${summary.supplierCode} / ` : ""}
              {summary.supplierName}
            </strong>
          </div>
          <div>
            <span>提交时间</span>
            <strong>{formatDateTime(summary.quotedAt)}</strong>
          </div>
          <div>
            <span>已收报价</span>
            <strong>{quoteRatio} 家</strong>
          </div>
          <div>
            <span>总报价</span>
            <strong>{formatNumber(summary.finalConfirmedPrice)}</strong>
          </div>
          <div>
            <span>交期</span>
            <strong>
              {summary.deliveryDate
                ? summary.deliveryDate
                : summary.deliveryDays !== null
                  ? `${summary.deliveryDays} 天`
                  : "-"}
            </strong>
          </div>
          <div>
            <span>备注</span>
            <strong>{summary.remark ?? "-"}</strong>
          </div>
        </div>
        <div className="buyer-quote-table-wrap">
          <table className="buyer-quote-table">
            <thead>
              <tr>
                <th>序号</th>
                <th>名称</th>
                <th>规格</th>
                <th>数量</th>
                <th>报价</th>
              </tr>
            </thead>
            <tbody>
              {rows.length > 0 ? (
                rows.map((row, index) => {
                  const detail = details[index] ?? {};
                  const drawingSource = { ...detail, ...row };
                  return (
                    <tr key={`${plainText(row.detailIndex ?? row.materialName ?? index)}:${index}`}>
                      <td>{plainText(row.detailIndex ?? index + 1)}</td>
                      <td>
                        <span>{plainText(row.materialName ?? detail.materialName ?? detail.partName)}</span>
                        <PurchaseDrawingPreviewButton source={drawingSource} />
                      </td>
                      <td>{plainText(row.specification ?? detail.specification)}</td>
                      <td>{plainText(row.quantity ?? detail.quantity)}</td>
                      <td>{hasLinePrices ? formatNumber(row.quotedPrice) : "-"}</td>
                    </tr>
                  );
                })
              ) : (
                <tr>
                  <td colSpan={5}>当前报价没有返回明细行。</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        <div className="buyer-quote-dialog-actions">
          <button className="workflow-secondary-button" disabled={busy} type="button" onClick={onClose}>
            <XCircle size={16} />
            <span>关闭</span>
          </button>
          <button
            className="workflow-primary-button"
            disabled={busy || !canSubmitBuyerQuote(notification)}
            type="button"
            onClick={() => onSubmitQuotes(notification)}
          >
            {busy ? <Loader2 className="spin" size={16} /> : <Send size={16} />}
            <span>截单比价并下单</span>
          </button>
        </div>
      </div>
    </div>
  );
}
