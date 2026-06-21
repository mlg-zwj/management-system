"use client";

import {
  compactValue,
  detailColumns,
  detailDisplayRecord,
  detailTotals,
  text,
  type DetailRow,
} from "./supplierOrderSessionModel";

type SupplierOrderDetailPanelProps = {
  canReply: boolean;
  linePrices: string[];
  onLinePriceChange: (index: number, value: string) => void;
  requiresPrice: boolean;
  rows: DetailRow[];
};

export function SupplierOrderDetailPanel({
  canReply,
  linePrices,
  onLinePriceChange,
  requiresPrice,
  rows,
}: SupplierOrderDetailPanelProps) {
  const detailRecords = rows.map((detail, index) => detailDisplayRecord(detail, index));
  const detailColumnKeys = detailColumns(detailRecords);
  const totals = detailTotals(rows);
  return (
    <section className="supplier-action-section supplier-detail-section">
      <div className="supplier-section-header">
        <div>
          <h3>料单明细</h3>
          <span>
            共 {rows.length} 条{totals.quantity ? `，数量 ${totals.quantity}` : ""}
            {totals.weight ? `，重量 ${totals.weight}` : ""}
            {totals.amount ? `，小计合计 ${totals.amount}` : ""}
          </span>
        </div>
        <strong>{requiresPrice ? "逐项填价" : "核对后接单"}</strong>
      </div>
      <div className="supplier-session-detail-table" data-rich="true">
        <div className="supplier-session-table-scroll">
          <table className="supplier-session-table">
            <thead>
              <tr>
                {detailColumnKeys.map((key) => (
                  <th key={key}>{key}</th>
                ))}
                {requiresPrice ? <th>报价</th> : null}
              </tr>
            </thead>
            <tbody>
              {detailRecords.length > 0 ? (
                detailRecords.map((detail, index) => (
                  <tr key={`${text(detail["物料名称"] ?? detail["零件"], "row")}:${index}`}>
                    {detailColumnKeys.map((key) => (
                      <td key={key}>{compactValue(key, detail[key])}</td>
                    ))}
                    {requiresPrice ? (
                      <td>
                        <input
                          inputMode="decimal"
                          placeholder="报价"
                          disabled={!canReply}
                          value={linePrices[index] ?? ""}
                          onChange={(event) => onLinePriceChange(index, event.target.value)}
                        />
                      </td>
                    ) : null}
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={detailColumnKeys.length + (requiresPrice ? 1 : 0) || 1}>
                    当前订单没有返回明细。
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
