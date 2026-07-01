"use client";

import { PurchaseDrawingPreviewButton } from "@/modules/procurement/workbench/PurchaseDrawingPreview";
import {
  compactValue,
  detailColumns,
  detailDisplayRecord,
  detailTotals,
  drawingInfoFromDetail,
  formatNumber,
  numberOrNull,
  quoteDetailQuantity,
  quoteLineAmount,
  remarkTextWithoutDrawingMeta,
  text,
  type DetailRow,
} from "./supplierOrderSessionModel";

const DRAWING_COLUMN = "\u56fe\u7eb8";
const REMARK_COLUMN = "\u5907\u6ce8";
const ORDER_QUANTITY_COLUMN = "\u8ba2\u8d2d\u6570\u91cf";
const QUANTITY_COLUMN = "\u6570\u91cf";
const SUBTOTAL_COLUMN = "\u5c0f\u8ba1";

function renderDrawingCell(detail: DetailRow) {
  const drawing = drawingInfoFromDetail(detail);
  if (!drawing.hasDrawing) {
    return "-";
  }
  const drawingSource = {
    ...detail,
    drawingStatus: drawing.statusLabel?.includes("\u65e0") ? "no_drawing" : "has_drawing",
    drawingStatusLabel: drawing.statusLabel ?? "\u6709\u56fe",
    drawingSource: drawing.source ?? undefined,
    drawingPreviewUrl: drawing.previewUrl ?? undefined,
    drawingFileName: drawing.fileName ?? undefined,
    materialName: detail.materialName ?? detail.material_name ?? detail.partName ?? detail.part_name,
  };
  return <PurchaseDrawingPreviewButton source={drawingSource} emptyLabel="-" />;
}

function renderQuoteSubtotal(linePrice: string | undefined, detail: DetailRow) {
  const unitPrice = numberOrNull(linePrice ?? "");
  if (unitPrice === null) {
    return "-";
  }
  return formatNumber(quoteLineAmount(unitPrice, quoteDetailQuantity(detail))) ?? "0";
}

function renderDetailCell(
  key: string,
  value: unknown,
  detail: DetailRow,
  linePrice: string | undefined,
  requiresPrice: boolean,
) {
  if (key === DRAWING_COLUMN) {
    return renderDrawingCell(detail);
  }
  if (key === QUANTITY_COLUMN) {
    return formatNumber(quoteDetailQuantity(detail)) ?? "-";
  }
  if (requiresPrice && key === SUBTOTAL_COLUMN) {
    return renderQuoteSubtotal(linePrice, detail);
  }
  if (key === REMARK_COLUMN) {
    return compactValue(key, remarkTextWithoutDrawingMeta(detail));
  }
  return compactValue(key, value);
}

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
  const hasVisibleRemark = rows.some((detail) => remarkTextWithoutDrawingMeta(detail));
  const hasDrawingColumn = rows.some((detail) => drawingInfoFromDetail(detail).hasDrawing);
  const detailColumnKeys = detailColumns(detailRecords).filter(
    (key) =>
      key !== QUANTITY_COLUMN &&
      key !== ORDER_QUANTITY_COLUMN &&
      (key !== REMARK_COLUMN || hasVisibleRemark),
  );
  const quantityInsertIndex = detailColumnKeys.indexOf(SUBTOTAL_COLUMN);
  detailColumnKeys.splice(quantityInsertIndex >= 0 ? quantityInsertIndex : detailColumnKeys.length, 0, QUANTITY_COLUMN);
  if (hasDrawingColumn && !detailColumnKeys.includes(DRAWING_COLUMN)) {
    const remarkIndex = detailColumnKeys.indexOf(REMARK_COLUMN);
    detailColumnKeys.splice(remarkIndex >= 0 ? remarkIndex : detailColumnKeys.length, 0, DRAWING_COLUMN);
  }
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
                      <td key={key}>
                        {renderDetailCell(key, detail[key], rows[index] ?? {}, linePrices[index], requiresPrice)}
                      </td>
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
