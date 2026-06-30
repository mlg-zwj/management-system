"use client";

import { Check, Loader2, XCircle } from "lucide-react";
import type { SupplierResponseInput } from "@/lib/api";
import type { SupplierInquiryPrompt } from "./supplierInquiryModel";

type SupplierInquiryResponsePanelProps = {
  busy: boolean;
  form: SupplierResponseInput;
  prompt: SupplierInquiryPrompt;
  onFormChange: (patch: Partial<SupplierResponseInput>) => void;
  onSubmit: (accepted: boolean) => void;
};

export function SupplierInquiryResponsePanel({
  busy,
  form,
  prompt,
  onFormChange,
  onSubmit,
}: SupplierInquiryResponsePanelProps) {
  const details = prompt.groupDetails ?? [];

  return (
    <section className="workflow-action-panel">
      <div className="workflow-action-heading">
        <div>
          <strong>供应商询单</strong>
          <span>{prompt.message ?? "请发送组内明细并确认供应商是否接单。"}</span>
        </div>
      </div>
      <div className="workflow-supplier-summary">
        <strong>{form.supplierName || form.supplierId || "当前候选供应商"}</strong>
        <span>
          {prompt.groupName ? `${prompt.groupName} · ` : ""}
          {details.length} 条明细
        </span>
      </div>
      <div className="workflow-detail-table">
        <div className="workflow-detail-row" data-header="true">
          <span>序号</span>
          <span>物料名称</span>
          <span>规格</span>
          <span>数量</span>
          <span>收货点</span>
          <span>备注</span>
        </div>
        {details.length > 0 ? (
          details.map((detail, index) => (
            <div className="workflow-detail-row" key={`${detail.detailId ?? detail.materialName ?? "detail"}:${index}`}>
              <span>{detail.index ?? index + 1}</span>
              <strong>{detail.materialName ?? "未命名物料"}</strong>
              <span>{detail.specification ?? "-"}</span>
              <span>
                {detail.quantity ?? "-"}
                {detail.unit ? ` ${detail.unit}` : ""}
              </span>
              <span>{detail.receiveSiteName ?? "-"}</span>
              <span>{detail.remark ?? "-"}</span>
            </div>
          ))
        ) : (
          <div className="workflow-detail-empty">当前采购决策详情未返回组内明细。</div>
        )}
      </div>
      <div className="workflow-inline-fields">
        <input
          placeholder="供应商ID"
          value={form.supplierId ?? ""}
          onChange={(event) => onFormChange({ supplierId: Number(event.target.value) || null })}
        />
        <input
          placeholder="供应商名称"
          value={form.supplierName ?? ""}
          onChange={(event) => onFormChange({ supplierName: event.target.value })}
        />
      </div>
      <div className="workflow-supplier-summary">
        <strong>{prompt.requiresPrice === false ? "订单交期" : "要求交期"}</strong>
        <span>{prompt.deliveryDate ?? "暂未返回"}</span>
      </div>
      <div className="workflow-inline-fields single">
        <input
          placeholder="供应商最终交期"
          type="date"
          value={dateInputValue(form.deliveryDate)}
          onChange={(event) => onFormChange({ deliveryDate: event.target.value || null })}
        />
      </div>
      {prompt.requiresPrice === false ? (
        <div className="workflow-supplier-summary">
          <strong>询价单已带价格</strong>
          <span>{form.finalConfirmedPrice ?? prompt.finalConfirmedPrice ?? "未返回"}</span>
        </div>
      ) : (
        <div className="workflow-inline-fields single">
          <input
            placeholder="最终价格"
            value={form.finalConfirmedPrice ?? ""}
            onChange={(event) => onFormChange({ finalConfirmedPrice: Number(event.target.value) || null })}
          />
        </div>
      )}
      <input
        className="workflow-full-input"
        placeholder="备注"
        value={form.remark ?? ""}
        onChange={(event) => onFormChange({ remark: event.target.value })}
      />
      <div className="workflow-actions">
        <button className="workflow-secondary-button" disabled={busy} type="button" onClick={() => onSubmit(false)}>
          <XCircle size={16} />
          <span>拒绝，询问下一家</span>
        </button>
        <button className="workflow-primary-button" disabled={busy} type="button" onClick={() => onSubmit(true)}>
          {busy ? <Loader2 className="spin" size={16} /> : <Check size={16} />}
          <span>同意接单并继续</span>
        </button>
      </div>
    </section>
  );
}

function dateInputValue(value: unknown) {
  if (typeof value !== "string" || !value.trim()) {
    return "";
  }
  const datePart = value.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})/);
  if (datePart) {
    return `${datePart[1]}-${datePart[2].padStart(2, "0")}-${datePart[3].padStart(2, "0")}`;
  }
  const parsed = new Date(value);
  if (!Number.isNaN(parsed.getTime())) {
    return parsed.toISOString().slice(0, 10);
  }
  return value.slice(0, 10);
}
