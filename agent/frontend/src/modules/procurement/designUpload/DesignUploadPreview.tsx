"use client";

import { useEffect, useState } from "react";
import { ClipboardList, Eye } from "lucide-react";
import type { InteractionRequest } from "@/components/AiRichMessage";
import type { StandardEvent } from "@/lib/api";
import { agentProxyPath, authHeaders } from "@/lib/apiTransport";

export type DesignUploadPreview = {
  id: string;
  idempotencyKey?: string | null;
  fileName: string;
  sheetType: string;
  sheetTypeLabel: string;
  statusLabel: string;
  moldCode?: string | null;
  rowCount: number;
  totalQuantityLabel?: string | null;
  errorCount: number;
  warningCount: number;
  missingCount: number;
  techRequirements: DesignUploadTechRequirements | null;
  columns: DesignUploadPreviewColumn[];
  rows: Array<Record<string, unknown>>;
  errors: string[];
  warnings: string[];
  missingItems: string[];
};

export type DesignUploadPreviewColumn = {
  key: string;
  label: string;
  valueKeys?: string[];
};

export type DesignUploadTechRequirements = {
  requirements: string[];
  toleranceRows: Array<Record<string, unknown>>;
};

type DesignUploadMessageLike = {
  role?: string | null;
  interaction?: InteractionRequest | null;
};

const DESIGN_UPLOAD_ROW_HIDDEN_COLUMNS = new Set([
  "tech_requirements",
  "techRequirements",
  "technical_requirements",
  "technicalRequirements",
]);

const DESIGN_UPLOAD_PREVIEW_COLUMN_LABELS: Record<string, string> = {
  seq: "序号",
  spec: "规格范围",
  diag_tol: "对角公差",
  diagTol: "对角公差",
  thick_tol: "厚度公差",
  thickTol: "厚度公差",
  length_tol: "长宽公差",
  lengthTol: "长宽公差",
  item_code_full: "编号",
  itemCodeFull: "编号",
  item_code: "编码",
  itemCode: "编码",
  part_no: "零件号",
  partNo: "零件号",
  item_name: "名称",
  itemName: "名称",
  part_name: "零件名称",
  partName: "零件名称",
  material_name: "材料名称",
  materialName: "材料名称",
  material_mark: "材质",
  materialMark: "材质",
  spec_raw: "规格",
  specRaw: "规格",
  specification: "规格",
  qty: "数量",
  quantity: "数量",
  unit: "单位",
  material_type: "材料类型",
  materialType: "材料类型",
  brand: "品牌",
  weight: "重量",
  post_treatment: "后处理",
  postTreatment: "后处理",
  drawing_flag: "图纸状态",
  drawingFlag: "图纸状态",
  drawing_match: "图纸匹配",
  drawingMatch: "图纸匹配",
  drawing_source: "图纸来源",
  drawingSource: "图纸来源",
  drawing_name: "图纸名称",
  drawingName: "图纸名称",
  drawing_file_name: "图纸文件",
  drawingFileName: "图纸文件",
  drawing_part_category: "图纸分类",
  drawingPartCategory: "图纸分类",
  drawing_preview_url: "图纸预览",
  drawingPreviewUrl: "图纸预览",
  milling_surface: "铣面",
  millingSurface: "铣面",
  grinding: "研磨",
  chamfer_c: "倒角C",
  chamferC: "倒角C",
  angle_degree: "角度",
  angleDegree: "角度",
  deep_cooling: "深冷",
  deepCooling: "深冷",
  tech_requirements: "技术要求",
  techRequirements: "技术要求",
};

const DESIGN_UPLOAD_HARDWARE_PREVIEW_COLUMNS: DesignUploadPreviewColumn[] = [
  {
    key: "hardware_item_name",
    label: "名称",
    valueKeys: ["item_name", "itemName", "material_name", "materialName", "part_name", "partName", "name", "名称"],
  },
  {
    key: "hardware_item_code",
    label: "编号",
    valueKeys: [
      "item_code_full",
      "itemCodeFull",
      "item_code",
      "itemCode",
      "part_no",
      "partNo",
      "material_no",
      "materialNo",
      "编号",
      "料号",
    ],
  },
  {
    key: "hardware_spec",
    label: "规格",
    valueKeys: ["spec_raw", "specRaw", "specification", "spec", "规格"],
  },
  {
    key: "hardware_qty",
    label: "数量",
    valueKeys: ["qty", "quantity", "数量"],
  },
  {
    key: "hardware_brand",
    label: "品牌",
    valueKeys: ["brand", "品牌"],
  },
  {
    key: "hardware_type",
    label: "类型",
    valueKeys: ["material_type", "materialType", "type", "类型", "材料类型"],
  },
  {
    key: "hardware_drawing",
    label: "图纸",
    valueKeys: ["drawing_flag", "drawingFlag", "drawing_name", "drawingName", "drawing_match", "drawingMatch", "图纸"],
  },
  {
    key: "hardware_remark",
    label: "备注",
    valueKeys: ["remark", "备注"],
  },
];

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getBoolean(value: unknown): boolean | null {
  return typeof value === "boolean" ? value : null;
}

function getBooleanLike(value: unknown): boolean | null {
  const direct = getBoolean(value);
  if (direct !== null) {
    return direct;
  }
  if (typeof value !== "string") {
    return null;
  }
  const normalized = value.trim().toLowerCase();
  if (["true", "1", "yes", "y"].includes(normalized)) {
    return true;
  }
  if (["false", "0", "no", "n"].includes(normalized)) {
    return false;
  }
  return null;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function getRecordArray(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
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

function textList(value: unknown) {
  return Array.isArray(value)
    ? value
        .map((item) => compactDisplayText(item) ?? (typeof item === "object" ? JSON.stringify(item) : ""))
        .filter((item) => item.trim().length > 0)
    : [];
}

function stripGeneratedUploadPrefix(fileName: string) {
  return fileName.replace(
    /^(?:[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})_/i,
    "",
  );
}

function normalizeGeneratedUploadFilenames(content: string) {
  const generatedFileNamePattern =
    /\b(?:[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})_([^\s，。]+?\.(?:xlsx|xls|csv))\b/gi;
  return content.replace(generatedFileNamePattern, "$1");
}

function designUploadDisplayFileName(fileName: string | null | undefined) {
  return stripGeneratedUploadPrefix(fileName?.trim() || "设计上传文件") || "设计上传文件";
}

function designUploadSheetTypeDisplay(value: unknown) {
  const raw = compactDisplayText(value) ?? "";
  const normalized = raw.toLowerCase();
  if (normalized.includes("steel") || normalized.includes("gang") || raw.includes("钢")) {
    return "钢料";
  }
  if (normalized.includes("hardware") || normalized.includes("wj") || raw.includes("五金")) {
    return "五金";
  }
  return raw || "设计料单";
}

function designUploadSheetTypeKey(value: unknown) {
  const raw = compactDisplayText(value) ?? "";
  const normalized = raw.toLowerCase();
  if (normalized.includes("steel") || normalized.includes("gang") || raw.includes("钢")) {
    return "steel";
  }
  if (normalized.includes("hardware") || normalized.includes("wj") || raw.includes("五金")) {
    return "hardware";
  }
  return normalized || raw;
}

function designUploadStatusLabel(state: Record<string, unknown>, errors: string[], missingItems: string[]) {
  const importStatus = firstCompactText([state], ["importStatus", "import_status", "status"])?.toLowerCase();
  if (importStatus === "imported") {
    return "已提交";
  }
  if (errors.length > 0 || missingItems.length > 0 || importStatus === "needs_fix") {
    return "需修正";
  }
  if (getBooleanLike(state.canImport ?? state.can_import) === true) {
    return "可提交";
  }
  return "已解析";
}

function designUploadPreviewRowsFromState(
  state: Record<string, unknown>,
  parseResult: Record<string, unknown>,
): Record<string, unknown>[] {
  const rows = getRecordArray(state.previewRows ?? state.preview_rows);
  if (rows.length > 0) {
    return rows;
  }
  for (const key of ["previewRows", "preview_rows", "rows", "items", "details"]) {
    const nestedRows = getRecordArray(parseResult[key]);
    if (nestedRows.length > 0) {
      return nestedRows;
    }
  }
  const data = getRecord(parseResult.data);
  return data ? designUploadPreviewRowsFromState(data, data) : [];
}

export function designUploadPreviewColumns(
  rows: Array<Record<string, unknown>>,
  sheetType?: string | null,
): DesignUploadPreviewColumn[] {
  if (sheetType === "hardware") {
    return DESIGN_UPLOAD_HARDWARE_PREVIEW_COLUMNS;
  }
  const keys: string[] = [];
  const seen = new Set<string>();
  rows.forEach((row) => {
    Object.keys(row).forEach((key) => {
      if (seen.has(key) || DESIGN_UPLOAD_ROW_HIDDEN_COLUMNS.has(key)) {
        return;
      }
      seen.add(key);
      keys.push(key);
    });
  });
  return keys.map((key) => ({
    key,
    label: DESIGN_UPLOAD_PREVIEW_COLUMN_LABELS[key] ?? key,
  }));
}

function designUploadPreviewColumnValue(row: Record<string, unknown>, column: DesignUploadPreviewColumn) {
  if (!column.valueKeys) {
    return row[column.key];
  }
  for (const key of column.valueKeys) {
    const value = row[key];
    if (value !== null && value !== undefined && value !== "") {
      return value;
    }
  }
  return undefined;
}

function designUploadDrawingPreviewUrl(row: Record<string, unknown>) {
  return firstCompactText(
    [row],
    [
      "drawing_preview_url",
      "drawingPreviewUrl",
      "preview_url",
      "previewUrl",
      "drawing_download_url",
      "drawingDownloadUrl",
      "download_url",
      "downloadUrl",
    ],
  );
}

function designUploadDrawingDownloadUrl(row: Record<string, unknown>) {
  return firstCompactText(
    [row],
    ["drawing_download_url", "drawingDownloadUrl", "download_url", "downloadUrl"],
  );
}

function designUploadDrawingTitle(row: Record<string, unknown>) {
  return (
    firstCompactText(
      [row],
      [
        "drawing_name",
        "drawingName",
        "drawing_file_name",
        "drawingFileName",
        "item_code_full",
        "itemCodeFull",
        "spec_raw",
        "specRaw",
      ],
    ) ?? "图纸预览"
  );
}

function designUploadDrawingSource(row: Record<string, unknown>) {
  return firstCompactText([row], ["drawing_source", "drawingSource", "drawing_category", "drawingCategory"]);
}

function designUploadDrawingFileText(row: Record<string, unknown>) {
  return [
    firstCompactText([row], ["drawing_file_name", "drawingFileName"]),
    firstCompactText([row], ["drawing_file_path", "drawingFilePath", "drawing_pdf", "drawingPdf"]),
  ]
    .filter(Boolean)
    .join(" ");
}

function designUploadDrawingIsImage(row: Record<string, unknown>) {
  return /\.(png|jpe?g|webp|bmp)(?:$|\?)/i.test(designUploadDrawingFileText(row));
}

function designUploadDrawingMimeType(row: Record<string, unknown>) {
  const fileText = designUploadDrawingFileText(row).toLowerCase();
  if (/\.png(?:$|\?)/i.test(fileText)) {
    return "image/png";
  }
  if (/\.jpe?g(?:$|\?)/i.test(fileText)) {
    return "image/jpeg";
  }
  if (/\.webp(?:$|\?)/i.test(fileText)) {
    return "image/webp";
  }
  if (/\.bmp(?:$|\?)/i.test(fileText)) {
    return "image/bmp";
  }
  if (/\.pdf(?:$|\?)/i.test(fileText)) {
    return "application/pdf";
  }
  return null;
}

function designUploadDrawingPrimaryUrl(row: Record<string, unknown>) {
  const previewUrl = designUploadDrawingPreviewUrl(row);
  const downloadUrl = designUploadDrawingDownloadUrl(row);
  if (designUploadDrawingSource(row) === "附图订购" && designUploadDrawingIsImage(row)) {
    return downloadUrl ?? previewUrl;
  }
  return previewUrl ?? downloadUrl;
}

function designUploadDrawingFrameUrl(url: string) {
  if (/^https?:\/\//i.test(url)) {
    return url;
  }
  return agentProxyPath(url.startsWith("/") ? url : `/${url}`);
}

async function fetchDesignUploadDrawingBlobUrl(url: string, fallbackMimeType?: string | null) {
  const response = await fetch(url, { headers: authHeaders() });
  if (!response.ok) {
    const body = await response.text();
    let message = body || `HTTP ${response.status}`;
    try {
      const parsed = JSON.parse(body) as { detail?: unknown; message?: unknown; msg?: unknown };
      message = String(parsed.detail ?? parsed.message ?? parsed.msg ?? message);
    } catch {
      // 非 JSON 错误保留原文。
    }
    throw new Error(message);
  }
  const blob = await response.blob();
  const responseMimeType = blob.type || response.headers.get("content-type") || "";
  const shouldUseFallbackMimeType =
    fallbackMimeType &&
    (!responseMimeType ||
      responseMimeType === "application/octet-stream" ||
      responseMimeType === "binary/octet-stream");
  return URL.createObjectURL(
    shouldUseFallbackMimeType ? new Blob([blob], { type: fallbackMimeType }) : blob,
  );
}

function designUploadRequirementLines(values: string[]) {
  return values.flatMap((value) =>
    value
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter(Boolean),
  );
}

function designUploadTechRequirementsFromValue(value: unknown): DesignUploadTechRequirements | null {
  if (Array.isArray(value)) {
    const requirements = designUploadRequirementLines(textList(value));
    return requirements.length > 0 ? { requirements, toleranceRows: [] } : null;
  }
  const record = getRecord(value);
  if (!record) {
    return null;
  }
  const requirements = designUploadRequirementLines(
    textList(
      record.requirements ??
        record.technicalRequirements ??
        record.technical_requirements ??
        record.items,
    ),
  );
  const rawToleranceRows = record.tolerance_table ?? record.toleranceTable;
  const toleranceRows = getRecordArray(rawToleranceRows);
  if (requirements.length === 0 && toleranceRows.length === 0) {
    return null;
  }
  return { requirements, toleranceRows };
}

function designUploadTechRequirementsFromState(
  state: Record<string, unknown>,
  parseResult: Record<string, unknown>,
  rows: Array<Record<string, unknown>>,
): DesignUploadTechRequirements | null {
  const candidates = [
    state.techRequirements,
    state.tech_requirements,
    state.technicalRequirements,
    state.technical_requirements,
    parseResult.techRequirements,
    parseResult.tech_requirements,
    parseResult.technicalRequirements,
    parseResult.technical_requirements,
    rows[0]?.techRequirements,
    rows[0]?.tech_requirements,
    rows[0]?.technicalRequirements,
    rows[0]?.technical_requirements,
  ];
  for (const candidate of candidates) {
    const normalized = designUploadTechRequirementsFromValue(candidate);
    if (normalized) {
      return normalized;
    }
  }
  return null;
}

function designUploadPreviewNestedValueSummary(value: Record<string, unknown>, columnKey: string) {
  if (["tech_requirements", "techRequirements"].includes(columnKey)) {
    const requirements = Array.isArray(value.requirements) ? value.requirements : [];
    const rawToleranceTable = value.tolerance_table ?? value.toleranceTable;
    const toleranceTable = Array.isArray(rawToleranceTable) ? rawToleranceTable : [];
    return (
      [
        requirements.length > 0 ? `技术要求 ${requirements.length} 条` : "",
        toleranceTable.length > 0 ? `公差表 ${toleranceTable.length} 行` : "",
      ]
        .filter(Boolean)
        .join("；") || "技术要求"
    );
  }
  return JSON.stringify(value);
}

export function designUploadPreviewCellValue(value: unknown, columnKey: string) {
  if (value === null || value === undefined || value === "") {
    return "-";
  }
  if (typeof value === "boolean") {
    return value ? "是" : "否";
  }
  if (typeof value === "string" || typeof value === "number") {
    return String(value);
  }
  if (Array.isArray(value)) {
    return value.length > 0 ? value.map((item) => compactDisplayText(item) ?? JSON.stringify(item)).join("；") : "-";
  }
  if (typeof value === "object") {
    return designUploadPreviewNestedValueSummary(value as Record<string, unknown>, columnKey);
  }
  return String(value);
}

export function designImportInteractionIdempotencyKey(interaction: InteractionRequest) {
  if (interaction.actionType !== "procurement.design_import.confirm") {
    return null;
  }
  const values = getRecord(interaction.values) ?? {};
  return getString(values.idempotencyKey) ?? getString(values.idempotency_key);
}

function designImportStateIdempotencyKey(value: unknown) {
  const state = getRecord(value);
  if (!state) {
    return null;
  }
  return getString(state.idempotencyKey) ?? getString(state.idempotency_key);
}

export function completedDesignImportIdempotencyKeys(
  events: StandardEvent[],
  sessionState: Record<string, unknown> | undefined,
) {
  const keys = new Set<string>();
  for (const event of events) {
    if (event.type !== "workflow.procurement.design_imported") {
      continue;
    }
    const key = designImportStateIdempotencyKey(event.payload);
    if (key) {
      keys.add(key);
    }
  }
  const current = getRecord(sessionState?.procurement_design_import);
  if (current?.importStatus === "imported" || current?.status === "imported") {
    const key = designImportStateIdempotencyKey(current);
    if (key) {
      keys.add(key);
    }
  }
  return keys;
}

function designUploadPreviewFromState(value: unknown): DesignUploadPreview | null {
  const state = getRecord(value);
  if (!state) {
    return null;
  }
  const parseResult = getRecord(state.parseResult ?? state.parse_result) ?? {};
  const previewRows = designUploadPreviewRowsFromState(state, parseResult);
  const fileName = designUploadDisplayFileName(
    firstCompactText(
      [state, parseResult],
      [
        "displayFileName",
        "display_file_name",
        "originalFilename",
        "original_filename",
        "fileName",
        "file_name",
      ],
    ),
  );
  const idempotencyKey = designImportStateIdempotencyKey(state);
  const parseSessionId = firstCompactText(
    [state, parseResult],
    ["parseSessionId", "parse_session_id", "sessionId", "session_id"],
  );
  const errors = textList(state.errors ?? parseResult.errors);
  const warnings = textList(state.warnings ?? parseResult.warnings);
  const missingItems = textList(state.missingItems ?? state.missing_items ?? parseResult.missingItems ?? parseResult.missing_items);
  const techRequirements = designUploadTechRequirementsFromState(state, parseResult, previewRows);
  const sheetTypeValue = state.sheetType ?? state.sheet_type ?? parseResult.sheetType ?? parseResult.sheet_type;
  const sheetType = designUploadSheetTypeKey(sheetTypeValue);
  return {
    id: idempotencyKey ?? [fileName, parseSessionId].filter(Boolean).join(":") ?? fileName,
    idempotencyKey,
    fileName,
    sheetType,
    sheetTypeLabel: designUploadSheetTypeDisplay(sheetTypeValue),
    statusLabel: designUploadStatusLabel(state, errors, missingItems),
    moldCode: firstCompactText([state, parseResult], ["moldCode", "mold_code"]),
    rowCount: previewRows.length,
    totalQuantityLabel: firstCompactText([state, parseResult], ["totalQuantity", "total_quantity"]),
    errorCount: errors.length,
    warningCount: warnings.length,
    missingCount: missingItems.length,
    techRequirements,
    columns: designUploadPreviewColumns(previewRows, sheetType),
    rows: previewRows,
    errors,
    warnings,
    missingItems,
  };
}

export function designUploadPreviewMap(
  events: StandardEvent[],
  sessionState: Record<string, unknown> | undefined,
) {
  const previews = new Map<string, DesignUploadPreview>();
  const addPreview = (value: unknown) => {
    const preview = designUploadPreviewFromState(value);
    if (!preview) {
      return;
    }
    previews.set(preview.id, preview);
    if (preview.idempotencyKey) {
      previews.set(preview.idempotencyKey, preview);
    }
  };
  for (const event of events) {
    if (
      event.type === "workflow.procurement.design_import_parsed" ||
      event.type === "workflow.procurement.design_imported"
    ) {
      addPreview(event.payload);
    }
  }
  addPreview(sessionState?.procurement_design_import);
  return previews;
}

export function designUploadPreviewForMessage(
  message: DesignUploadMessageLike,
  previews: Map<string, DesignUploadPreview>,
) {
  if (message.role !== "assistant") {
    return null;
  }
  const key = message.interaction ? designImportInteractionIdempotencyKey(message.interaction) : null;
  return key ? previews.get(key) ?? null : null;
}

export function normalizeDesignImportAssistantContent(content: string) {
  const parsedMatch = content.match(/^(设计文件\s+.+?\s+已解析完成)，识别\s+\d+\s+条明细，请确认后导入生成采购申请。$/);
  if (parsedMatch) {
    return normalizeGeneratedUploadFilenames(`${parsedMatch[1]}，可提交采购申请。`);
  }
  const duplicateMatch = content.match(
    /^(设计文件\s+.+?)\s+已解析，但存在\s+\d+\s+个异常：duplicate upload:\s*([A-Za-z0-9_.-]+)。请修正后再上传。$/i,
  );
  if (duplicateMatch) {
    return normalizeGeneratedUploadFilenames(
      `${duplicateMatch[1]} 检测到重复上传，已存在采购申请：${duplicateMatch[2]}，请勿重复提交。`,
    );
  }
  const importedMatch = content.match(/^已生成采购申请，requestId：[^，。]+，requestNo：([^。]+)。.*$/);
  if (importedMatch) {
    return `已提交采购申请：${importedMatch[1]}。`;
  }
  return normalizeGeneratedUploadFilenames(content);
}

function DesignUploadTechRequirementsPanel({
  requirements,
}: {
  requirements: DesignUploadTechRequirements;
}) {
  const toleranceColumns = designUploadPreviewColumns(requirements.toleranceRows);
  return (
    <section className="design-upload-tech-card">
      <div className="design-upload-tech-heading">
        <strong>全局技术要求</strong>
        <span>
          {requirements.requirements.length} 条要求
          {requirements.toleranceRows.length > 0 ? ` / ${requirements.toleranceRows.length} 行公差表` : ""}
        </span>
      </div>
      {requirements.requirements.length > 0 ? (
        <div className="design-upload-tech-list">
          {requirements.requirements.map((item, index) => (
            <p key={`${index}:${item}`}>{item}</p>
          ))}
        </div>
      ) : null}
      {requirements.toleranceRows.length > 0 ? (
        <div className="design-upload-tech-table-wrap">
          <table className="ai-data-table design-upload-tech-table">
            <thead>
              <tr>
                {toleranceColumns.map((column) => (
                  <th key={column.key}>{column.label}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {requirements.toleranceRows.map((row, rowIndex) => (
                <tr key={`tolerance:${rowIndex}`}>
                  {toleranceColumns.map((column) => (
                    <td key={column.key}>{designUploadPreviewCellValue(row[column.key], column.key)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}

export function DesignUploadFilePreview({ preview }: { preview: DesignUploadPreview }) {
  const visibleRows = preview.rows;
  const visibleColumns = preview.columns;
  const [drawingPreview, setDrawingPreview] = useState<{
    title: string;
    url: string;
    sourceUrl: string;
    canEmbed: boolean;
    isImage: boolean;
    mimeType?: string | null;
    loading?: boolean;
    error?: string;
    objectUrl?: string;
  } | null>(null);
  useEffect(() => {
    const objectUrl = drawingPreview?.objectUrl;
    return () => {
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }
    };
  }, [drawingPreview?.objectUrl]);
  const openDrawingPreview = async (preview: {
    title: string;
    sourceUrl: string;
    canEmbed: boolean;
    isImage: boolean;
    mimeType?: string | null;
  }) => {
    if (!preview.canEmbed) {
      setDrawingPreview({ ...preview, url: preview.sourceUrl });
      return;
    }
    setDrawingPreview({ ...preview, url: "", loading: true });
    try {
      const objectUrl = await fetchDesignUploadDrawingBlobUrl(preview.sourceUrl, preview.mimeType);
      setDrawingPreview({ ...preview, url: objectUrl, objectUrl });
    } catch (error) {
      setDrawingPreview({
        ...preview,
        url: preview.sourceUrl,
        canEmbed: false,
        error: error instanceof Error ? error.message : "图纸加载失败",
      });
    }
  };
  const issueItems = [...preview.errors, ...preview.missingItems, ...preview.warnings].slice(0, 3);
  const summary = [
    preview.sheetTypeLabel,
    `${preview.rowCount} 条明细`,
    preview.moldCode ? `模号 ${preview.moldCode}` : "",
    preview.errorCount + preview.missingCount > 0
      ? `${preview.errorCount + preview.missingCount} 个异常`
      : preview.warningCount > 0
        ? `${preview.warningCount} 个提醒`
        : "",
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <details className="design-upload-file-preview">
      <summary>
        <span className="design-upload-preview-icon">
          <ClipboardList size={16} />
        </span>
        <span className="design-upload-preview-title">
          <strong>{preview.fileName}</strong>
          <span>{summary}</span>
        </span>
        <span className="design-upload-preview-action">
          <Eye size={14} />
          <span>预览文件</span>
        </span>
      </summary>
      <div className="design-upload-preview-body">
        <div className="design-upload-preview-stats">
          <span>
            <b>{preview.sheetTypeLabel}</b>
            料单类型
          </span>
          <span>
            <b>{preview.rowCount}</b>
            明细行
          </span>
          <span>
            <b>{preview.totalQuantityLabel ?? "-"}</b>
            合计数量
          </span>
          <span>
            <b>{preview.statusLabel}</b>
            当前状态
          </span>
        </div>

        {preview.techRequirements ? (
          <DesignUploadTechRequirementsPanel requirements={preview.techRequirements} />
        ) : null}

        {visibleRows.length > 0 ? (
          <div className="design-upload-preview-table-wrap">
            <table className="ai-data-table design-upload-preview-table">
              <thead>
                <tr>
                  {visibleColumns.map((column) => (
                    <th key={column.key}>{column.label}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {visibleRows.map((row, rowIndex) => (
                  <tr key={`${preview.id}:${rowIndex}`}>
                    {visibleColumns.map((column) => (
                      <td key={column.key}>
                        {column.key === "hardware_drawing" ? (
                          <DesignUploadDrawingCell row={row} openPreview={openDrawingPreview} />
                        ) : (
                          designUploadPreviewCellValue(designUploadPreviewColumnValue(row, column), column.key)
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            <span className="design-upload-preview-more">
              共显示 {visibleRows.length} 行 / {visibleColumns.length} 列
            </span>
          </div>
        ) : (
          <span className="design-upload-preview-empty">暂未识别到可预览明细</span>
        )}

        {issueItems.length > 0 ? (
          <div className="design-upload-preview-issues">
            <strong>解析提醒</strong>
            {issueItems.map((item, index) => (
              <span key={`${item}-${index}`}>{item}</span>
            ))}
          </div>
        ) : null}
      </div>
      {drawingPreview ? (
        <div className="design-upload-drawing-dialog-backdrop" role="presentation" onClick={() => setDrawingPreview(null)}>
          <section
            className="design-upload-drawing-dialog"
            role="dialog"
            aria-modal="true"
            aria-label={drawingPreview.title}
            onClick={(event) => event.stopPropagation()}
          >
            <header className="design-upload-drawing-dialog__header">
              <div>
                <span>图纸预览</span>
                <h3>{drawingPreview.title}</h3>
              </div>
              <div className="design-upload-drawing-dialog__actions">
                <a href={drawingPreview.url || drawingPreview.sourceUrl} target="_blank" rel="noreferrer">
                  新窗口打开
                </a>
                <button type="button" aria-label="关闭图纸预览" onClick={() => setDrawingPreview(null)}>
                  ×
                </button>
              </div>
            </header>
            <div className="design-upload-drawing-dialog__body">
              {drawingPreview.loading ? (
                <div className="design-upload-drawing-dialog__fallback">
                  <strong>正在加载图纸</strong>
                  <span>正在通过 Agent 代理读取 ERP 图纸文件。</span>
                </div>
              ) : drawingPreview.canEmbed ? (
                drawingPreview.isImage ? (
                  <img src={drawingPreview.url} alt={drawingPreview.title} />
                ) : (
                  <iframe src={drawingPreview.url} title={drawingPreview.title} />
                )
              ) : (
                <div className="design-upload-drawing-dialog__fallback">
                  <strong>当前图纸不能直接在 Agent 弹窗内预览</strong>
                  <span>{drawingPreview.error || "请使用右上角“新窗口打开”查看或下载原始图纸。"}</span>
                </div>
              )}
            </div>
          </section>
        </div>
      ) : null}
    </details>
  );
}

function DesignUploadDrawingCell({
  row,
  openPreview,
}: {
  row: Record<string, unknown>;
  openPreview: (preview: {
    title: string;
    sourceUrl: string;
    canEmbed: boolean;
    isImage: boolean;
    mimeType?: string | null;
  }) => void;
}) {
  const value = designUploadPreviewCellValue(designUploadPreviewColumnValue(row, DESIGN_UPLOAD_HARDWARE_PREVIEW_COLUMNS[6]), "hardware_drawing");
  const previewUrl = designUploadDrawingPrimaryUrl(row);
  if (!previewUrl || value === "-") {
    return <>{value}</>;
  }
  const title = designUploadDrawingTitle(row);
  const isImage = designUploadDrawingIsImage(row);
  const source = designUploadDrawingSource(row);
  const mimeType = designUploadDrawingMimeType(row);
  return (
    <button
      type="button"
      className="design-upload-drawing-link"
      onClick={() =>
        openPreview({
          title,
          sourceUrl: designUploadDrawingFrameUrl(previewUrl),
          canEmbed: isImage || source !== "附图订购",
          isImage,
          mimeType,
        })
      }
    >
      {value}
    </button>
  );
}
