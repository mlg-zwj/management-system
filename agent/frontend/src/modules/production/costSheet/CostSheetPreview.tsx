"use client";

import { useEffect, useState } from "react";
import { ClipboardList, Eye, X } from "lucide-react";
import type { ProductionCostSheetPreview as ProductionCostSheetPreviewResponse } from "@/lib/api";

export type CostSheetPreviewColumn = {
  key: string;
  label: string;
  index: number;
};

export type CostSheetPreviewSheet = {
  name: string;
  rowCount: number;
  columnCount: number;
  columns: CostSheetPreviewColumn[];
  rows: Array<Record<string, unknown>>;
};

export type CostSheetPreview = {
  id: string;
  fileName: string;
  sheets: CostSheetPreviewSheet[];
  summary: unknown;
};

type CostSheetWidgetLike = {
  type?: unknown;
  data?: unknown;
};

type CostSheetMessageLike<TWidget extends CostSheetWidgetLike> = {
  id: string;
  widgets?: TWidget[];
};

const COST_SHEET_CARD_ROW_LIMIT = 5;
const COST_SHEET_CARD_COLUMN_LIMIT = 6;
const COST_SHEET_MODAL_ROW_LIMIT = 300;
const COST_SHEET_MODAL_COLUMN_LIMIT = 80;

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getNumberLike(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim()) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function compactDisplayText(value: unknown): string | null {
  if (value === null || value === undefined) {
    return null;
  }
  if (typeof value === "string") {
    const text = value.trim();
    return text ? text : null;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return null;
}

function firstCompactText(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): string | null {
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
  return null;
}

function stripGeneratedUploadPrefix(fileName: string) {
  return fileName.replace(
    /^(?:[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})_/i,
    "",
  );
}

function costSheetDisplayFileName(fileName: string | null | undefined) {
  return stripGeneratedUploadPrefix(fileName?.trim() || "核算清单") || "核算清单";
}

function costSheetSourceRecord(response: ProductionCostSheetPreviewResponse): Record<string, unknown> {
  const root = getRecord(response) ?? {};
  const preview = getRecord(root.preview);
  if (preview) {
    return preview;
  }
  const data = getRecord(root.data);
  return data ? { ...root, ...data } : root;
}

function normalizeCostSheetColumn(value: unknown, index: number): CostSheetPreviewColumn {
  const record = getRecord(value);
  if (!record) {
    const key = typeof value === "string" && value.trim() ? value.trim() : `column_${index + 1}`;
    return { key, label: key, index };
  }
  const key =
    firstCompactText([record], ["key", "field", "prop", "name", "id"]) ??
    `column_${index + 1}`;
  const label =
    firstCompactText([record], ["label", "title", "header", "name", "key", "field", "prop"]) ??
    key;
  return { key, label, index };
}

function inferCostSheetColumns(rows: unknown[]): CostSheetPreviewColumn[] {
  const keys: string[] = [];
  const seen = new Set<string>();
  let arrayColumnCount = 0;
  rows.slice(0, 20).forEach((row) => {
    if (Array.isArray(row)) {
      arrayColumnCount = Math.max(arrayColumnCount, row.length);
      return;
    }
    const record = getRecord(row);
    if (!record) {
      return;
    }
    Object.keys(record).forEach((key) => {
      if (!seen.has(key)) {
        seen.add(key);
        keys.push(key);
      }
    });
  });
  if (keys.length > 0) {
    return keys.map((key, index) => ({ key, label: key, index }));
  }
  return Array.from({ length: arrayColumnCount }, (_, index) => ({
    key: `column_${index + 1}`,
    label: `列 ${index + 1}`,
    index,
  }));
}

function normalizeCostSheetRows(rows: unknown[], columns: CostSheetPreviewColumn[]) {
  return rows.flatMap((row) => {
    const record = getRecord(row);
    if (record) {
      const values = getRecord(record.values);
      if (values) {
        const normalized: Record<string, unknown> = {};
        columns.forEach((column) => {
          normalized[column.key] =
            values[column.key] ??
            values[column.label] ??
            values[`列${column.index + 1}`] ??
            values[`column_${column.index + 1}`];
        });
        return [normalized];
      }
      return [record];
    }
    if (Array.isArray(row)) {
      const next: Record<string, unknown> = {};
      row.forEach((value, index) => {
        next[columns[index]?.key ?? `column_${index + 1}`] = value;
      });
      return [next];
    }
    if (row === null || row === undefined) {
      return [];
    }
    return [{ value: row }];
  });
}

function normalizeCostSheetSheet(value: unknown, index: number): CostSheetPreviewSheet {
  const sheet = getRecord(value) ?? {};
  const rawRows =
    (Array.isArray(sheet.rows) ? sheet.rows : null) ??
    (Array.isArray(sheet.previewRows) ? sheet.previewRows : null) ??
    (Array.isArray(sheet.preview_rows) ? sheet.preview_rows : null) ??
    [];
  const rawColumns = Array.isArray(sheet.columns) ? sheet.columns : [];
  const columns = rawColumns.length > 0
    ? rawColumns.map(normalizeCostSheetColumn)
    : inferCostSheetColumns(rawRows);
  const rows = normalizeCostSheetRows(rawRows, columns);
  const rowCount =
    getNumberLike(sheet.rowCount ?? sheet.row_count ?? sheet.totalRows ?? sheet.total_rows) ??
    rows.length;
  const columnCount =
    getNumberLike(sheet.columnCount ?? sheet.column_count ?? sheet.totalColumns ?? sheet.total_columns) ??
    columns.length;
  return {
    name: firstCompactText([sheet], ["name", "sheetName", "sheet_name", "title"]) ?? `Sheet ${index + 1}`,
    rowCount,
    columnCount,
    columns,
    rows,
  };
}

export function normalizeCostSheetPreview(
  response: ProductionCostSheetPreviewResponse,
  fallbackFileName: string,
  id: string,
): CostSheetPreview {
  const source = costSheetSourceRecord(response);
  const fileInfo = getRecord(source.file) ?? {};
  const sheetsValue = Array.isArray(source.sheets) ? source.sheets : [];
  const fallbackSheet =
    sheetsValue.length === 0 && (Array.isArray(source.rows) || Array.isArray(source.previewRows) || Array.isArray(source.preview_rows))
      ? [source]
      : [];
  const sheets = (sheetsValue.length > 0 ? sheetsValue : fallbackSheet).map(normalizeCostSheetSheet);
  return {
    id,
    fileName: costSheetDisplayFileName(
      firstCompactText([source, fileInfo], ["fileName", "file_name", "originalFilename", "original_filename"]) ??
        fallbackFileName,
    ),
    sheets,
    summary: source.summary,
  };
}

function costSheetPreviewDataFromWidget(widget: CostSheetWidgetLike): ProductionCostSheetPreviewResponse | null {
  const record = getRecord(widget);
  if (!record || getString(record.type) !== "production_cost_sheet_preview") {
    return null;
  }
  return (getRecord(record.data) ?? record) as ProductionCostSheetPreviewResponse;
}

export function costSheetPreviewForMessage<TWidget extends CostSheetWidgetLike>(
  message: CostSheetMessageLike<TWidget>,
  previewsByMessageId: Record<string, CostSheetPreview>,
): CostSheetPreview | null {
  const preview = previewsByMessageId[message.id];
  if (preview) {
    return preview;
  }
  const widgetPreview = (message.widgets ?? [])
    .map(costSheetPreviewDataFromWidget)
    .find((item): item is ProductionCostSheetPreviewResponse => item !== null);
  return widgetPreview ? normalizeCostSheetPreview(widgetPreview, "核算清单", message.id) : null;
}

export function withoutCostSheetPreviewWidgets<TWidget extends CostSheetWidgetLike>(
  widgets: TWidget[] | undefined,
): TWidget[] | undefined {
  if (!widgets) {
    return undefined;
  }
  return widgets.filter((widget) => costSheetPreviewDataFromWidget(widget) === null);
}

function costSheetCellValue(value: unknown) {
  if (value === null || value === undefined || value === "") {
    return "-";
  }
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return compactDisplayText(value) ?? JSON.stringify(value);
}

function isCostSheetHiddenColumn(column: CostSheetPreviewColumn) {
  const label = `${column.label} ${column.key}`.trim();
  return label.includes("异常");
}

function costSheetVisibleColumns(columns: CostSheetPreviewColumn[]) {
  return columns.filter((column) => !isCostSheetHiddenColumn(column));
}

function costSheetSummaryUnit(label: string) {
  if (label.includes("数量") || label.includes("件数")) {
    return "件";
  }
  if (label.includes("费") || label.includes("金额") || label.includes("总计") || label.includes("合计")) {
    return "元";
  }
  return "";
}

function costSheetSummaryItems(summary: unknown): Array<{ label: string; value: string }> {
  const record = getRecord(summary);
  if (!record) {
    const text = compactDisplayText(summary);
    return text ? [{ label: "摘要", value: text }] : [];
  }
  const totals = getRecord(record.totals);
  if (totals) {
    return Object.entries(totals)
      .map(([, value]) => {
        const item = getRecord(value);
        if (!item) {
          return null;
        }
        const label = firstCompactText([item], ["label", "name", "title"]);
        const sum = item.sum ?? item.value ?? item.amount;
        const displayValue = costSheetCellValue(sum);
        const unit = label ? costSheetSummaryUnit(label) : "";
        return label && displayValue !== "-" ? { label, value: unit ? `${displayValue} ${unit}` : displayValue } : null;
      })
      .filter((item): item is { label: string; value: string } => item !== null)
      .slice(0, 8);
  }
  return Object.entries(record)
    .filter(([key]) => !["total", "totals"].includes(key.toLowerCase()))
    .map(([key, value]) => ({ label: key, value: costSheetCellValue(value) }))
    .filter((item) => item.value !== "-")
    .slice(0, 4);
}

function CostSheetPreviewTable({
  columns,
  rows,
  rowLimit,
  columnLimit,
}: {
  columns: CostSheetPreviewColumn[];
  rows: Array<Record<string, unknown>>;
  rowLimit: number;
  columnLimit: number;
}) {
  const visibleColumns = costSheetVisibleColumns(columns).slice(0, columnLimit);
  const visibleRows = rows.slice(0, rowLimit);
  if (visibleRows.length === 0 || visibleColumns.length === 0) {
    return <span className="cost-sheet-preview-empty">暂未识别到可预览明细</span>;
  }
  return (
    <>
      <div className="cost-sheet-preview-table-wrap">
        <table className="ai-data-table cost-sheet-preview-table">
          <thead>
            <tr>
              {visibleColumns.map((column) => (
                <th data-column-key={column.key} key={column.key}>
                  {column.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visibleRows.map((row, rowIndex) => (
              <tr key={rowIndex}>
                {visibleColumns.map((column) => (
                  <td data-column-key={column.key} key={column.key}>
                    {costSheetCellValue(row[column.key])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <span className="cost-sheet-preview-more">
        当前显示 {visibleRows.length}/{rows.length} 行，{visibleColumns.length}/{costSheetVisibleColumns(columns).length} 列
      </span>
    </>
  );
}

export function CostSheetPreviewCard({
  preview,
  onOpen,
}: {
  preview: CostSheetPreview;
  onOpen: (preview: CostSheetPreview) => void;
}) {
  const firstSheet = preview.sheets[0];
  const totalRows = preview.sheets.reduce((sum, sheet) => sum + sheet.rowCount, 0);
  const totalColumns = preview.sheets.reduce((max, sheet) => Math.max(max, sheet.columnCount), 0);
  const summary = [
    `${preview.sheets.length || 0} 个 sheet`,
    `${totalRows} 行`,
    totalColumns > 0 ? `${totalColumns} 列` : "",
    firstSheet?.name ?? "",
  ].filter(Boolean).join(" · ");

  return (
    <section className="cost-sheet-preview-card">
      <div className="cost-sheet-preview-card__header">
        <span className="design-upload-preview-icon">
          <ClipboardList size={16} />
        </span>
        <span className="design-upload-preview-title">
          <strong>{preview.fileName}</strong>
          <span>{summary || "核算清单预览"}</span>
        </span>
        <button className="cost-sheet-preview-open" type="button" onClick={() => onOpen(preview)}>
          <Eye size={14} />
          <span>打开大表</span>
        </button>
      </div>
      {firstSheet ? (
        <CostSheetPreviewTable
          columns={firstSheet.columns}
          columnLimit={COST_SHEET_CARD_COLUMN_LIMIT}
          rowLimit={COST_SHEET_CARD_ROW_LIMIT}
          rows={firstSheet.rows}
        />
      ) : (
        <span className="cost-sheet-preview-empty">后端未返回可预览 sheet</span>
      )}
    </section>
  );
}

export function CostSheetPreviewModal({
  preview,
  onClose,
}: {
  preview: CostSheetPreview;
  onClose: () => void;
}) {
  const [activeSheetIndex, setActiveSheetIndex] = useState(0);
  useEffect(() => {
    setActiveSheetIndex(0);
  }, [preview.id]);
  const activeSheet = preview.sheets[activeSheetIndex] ?? preview.sheets[0] ?? null;
  const summaryItems = costSheetSummaryItems(preview.summary);

  return (
    <div className="cost-sheet-dialog-backdrop" role="presentation" onClick={onClose}>
      <section
        aria-modal="true"
        className="cost-sheet-dialog"
        role="dialog"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="cost-sheet-dialog__header">
          <div>
            <span>只读预览</span>
            <h2>{preview.fileName}</h2>
          </div>
          <button aria-label="关闭" type="button" onClick={onClose}>
            <X size={18} />
          </button>
        </header>
        {summaryItems.length > 0 ? (
          <div className="cost-sheet-dialog__summary">
            {summaryItems.map((item) => (
              <div key={item.label}>
                <span>{item.label}</span>
                <strong>{item.value}</strong>
              </div>
            ))}
          </div>
        ) : null}
        {preview.sheets.length > 1 ? (
          <div className="cost-sheet-dialog__tabs" role="tablist" aria-label="核算清单 sheet">
            {preview.sheets.map((sheet, index) => (
              <button
                aria-selected={index === activeSheetIndex}
                data-active={index === activeSheetIndex}
                key={`${sheet.name}:${index}`}
                role="tab"
                type="button"
                onClick={() => setActiveSheetIndex(index)}
              >
                {sheet.name}
              </button>
            ))}
          </div>
        ) : null}
        <div className="cost-sheet-dialog__body">
          {activeSheet ? (
            <section className="cost-sheet-dialog__sheet">
              <div className="cost-sheet-dialog__sheet-heading">
                <strong>{activeSheet.name}</strong>
                <span>
                  显示 {activeSheet.rows.length} 行 / 原表 {activeSheet.rowCount} 行，{activeSheet.columnCount} 列
                </span>
              </div>
              <CostSheetPreviewTable
                columns={activeSheet.columns}
                columnLimit={COST_SHEET_MODAL_COLUMN_LIMIT}
                rowLimit={COST_SHEET_MODAL_ROW_LIMIT}
                rows={activeSheet.rows}
              />
            </section>
          ) : (
            <span className="cost-sheet-preview-empty">后端未返回可预览 sheet</span>
          )}
        </div>
      </section>
    </div>
  );
}
