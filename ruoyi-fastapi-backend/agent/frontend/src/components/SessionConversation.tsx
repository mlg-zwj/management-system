"use client";

/**
 * 会话完整聊天界面，包含文件上传、采购决策提示、用户/助手消息
 * 和实时工作流事件。
 */

import {
  Fragment,
  FormEvent,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ChangeEvent,
  type KeyboardEvent,
} from "react";
import { useRouter } from "next/navigation";
import {
  ArrowUp,
  Bot,
  Check,
  ChevronDown,
  ChevronRight,
  ClipboardList,
  Eye,
  AlertTriangle,
  Loader2,
  Paperclip,
  RefreshCw,
  Send,
  UserRound,
  X,
  XCircle,
} from "lucide-react";
import {
  AiRichMessage,
  type InteractionRequest,
  type InteractionSubmission,
  type InteractionState,
  type MessageWidget,
  type MessageMetrics,
  type UIAction,
} from "@/components/AiRichMessage";
import { SupplierOrderSessionPanel } from "@/components/SupplierOrderSessionPanel";
import {
  sendMessage,
  bootstrapProcurementApproval,
  confirmProcurementDesignImport,
  createSession,
  ensureBuyerSupplierOrderSession,
  ensureRoleResidentSession,
  ensureSupplierResidentSession,
  listProcurementPurchaseOrders,
  listBuyerTaskReceiveSites,
  openProcurementApprovalDetail,
  parseProcurementDesignUpload,
  publishBuyerProcurementTaskInquiry,
  refreshBuyerProcurementTaskSplitDetail,
  submitProcurementApprovalAction,
  submitProcurementQuotesToErp,
  submitProcurementReceiveSites,
  submitProcurementSupplierResponse,
  type AttachmentRef,
  type BuyerQuoteNotification,
  type BuyerProcurementTask,
  type BuyerReceiveSiteOption,
  type BuyerTaskAwardResult,
  type BuyerTaskRouteAction,
  type BuyerTaskRoutePreview,
  type DesignUploadSheetType,
  type ProcurementOrderAssignment,
  type ProcurementPurchaseOrder,
  type PublishBuyerInquiryResult,
  type ReceiveSiteAssignment,
  type StandardEvent,
  type SupplierResponseInput,
} from "@/lib/api";
import { withEmbeddedErpParams } from "@/lib/auth";
import { localizeGeneratedMessage, t } from "@/lib/localization";
import { useLocalSettings } from "@/lib/useLocalSettings";
import type { LocalSettings } from "@/lib/localSettings";
import {
  normalizeRoleResidentKey,
  roleCapabilities,
  roleWorkbenchForRole,
  type ApprovalProfile,
} from "@/lib/roleProfiles";
import { sessionSummaryUpdatedAt } from "@/lib/sessionSummary";
import { useSessionStore, type PendingSessionLaunch } from "@/stores/session";

const DESIGN_UPLOAD_SHEET_TYPES: Array<{ value: DesignUploadSheetType; label: string }> = [
  { value: "hardware", label: "五金" },
  { value: "steel", label: "钢料" },
];

type BuyerTaskReceiveSiteOption = BuyerReceiveSiteOption & {
  value: string;
  label: string;
  aliases: string[];
};

const DEFAULT_BUYER_RECEIVE_SITE_KEYWORDS = ["qingdao", "青岛", "qd"];

const BUYER_RECEIVE_SITE_FALLBACKS: BuyerTaskReceiveSiteOption[] = [
  {
    value: "qingdao",
    label: "青岛",
    aliases: ["qingdao", "青岛", "qd"],
    receiveSiteId: 1,
    receiveSiteName: "青岛",
    receiveSiteType: "factory",
    receiveAddressSnapshot: "青岛",
  },
  {
    value: "jiangsu",
    label: "江苏",
    aliases: ["jiangsu", "江苏", "js"],
    receiveSiteId: 2,
    receiveSiteName: "江苏",
    receiveSiteType: "factory",
    receiveAddressSnapshot: "江苏",
  },
];

type ApprovalTodoRow = {
  requestId: string;
  requestNo: string;
  title: string;
  taskId?: string;
  sourceMode?: string;
};

function approvalStateKey(profile: ApprovalProfile) {
  return profile === "purchase_manager" ? "purchase_manager_approval" : "design_order_transfer";
}

function approvalProfileLabel(profile: ApprovalProfile) {
  return profile === "purchase_manager" ? "采购主管审批" : "设计主管审批";
}

function designUploadSheetTypeLabel(value: DesignUploadSheetType) {
  return DESIGN_UPLOAD_SHEET_TYPES.find((item) => item.value === value)?.label ?? "五金";
}

function isMissingSessionError(error: unknown) {
  return error instanceof Error && error.message.includes("当前会话在后端不存在");
}

function replaceSessionIdInCurrentUrl(sessionId: string) {
  if (typeof window === "undefined") {
    return `/session/${sessionId}`;
  }
  const url = new URL(window.location.href);
  url.pathname = `/session/${sessionId}`;
  return `${url.pathname}${url.search}${url.hash}`;
}

type ChatMessage = {
  id: string;
  seq?: number;
  role: "assistant" | "user";
  content: string;
  meta?: string;
  streaming?: boolean;
  reasoningContent?: string;
  metrics?: MessageMetrics;
  uiActions?: UIAction[];
  widgets?: MessageWidget[];
  interaction?: InteractionRequest;
};

type WorkflowToast = {
  id: string;
  title: string;
  step: string;
  content: string;
};

type BuyerExceptionFormState = {
  orderId: string;
  anchorMessageId: string;
  submitted: boolean;
};

type SupplierOrderTimelineItem = {
  id: string;
  order: ProcurementOrderAssignment;
  seq: number;
};

type BuyerQuoteTimelineItem = {
  id: string;
  notification: BuyerQuoteNotification;
  seq: number;
};

type BuyerProcurementTaskTimelineItem = {
  id: string;
  task: BuyerProcurementTask;
  seq: number;
};

type PurchaseWorkbenchAction = "materials" | "split" | "inquiry" | "order" | "acceptance" | "followup" | "exception";

type PurchaseWorkbenchStatusTone = "pending" | "active" | "success" | "accepting" | "done" | "muted";

type PurchaseWorkbenchDetail = {
  id: string;
  moldNo?: string;
  materialTypeLabel: string;
  splitTypeLabel: string;
  itemName: string;
  partNo?: string;
  specification: string;
  quantityLabel: string;
  totalQuantityLabel: string;
  deliveredQuantityLabel: string;
  inboundQuantityLabel: string;
  statusLabel: string;
  warehouseStatusLabel: string;
  shortageLabel: string;
  receiveSiteName?: string;
};

type PurchaseWorkbenchSupplierTask = {
  id: string;
  supplierId?: string;
  supplierCode?: string;
  supplierName: string;
  priorityIndex?: number | null;
  status: string;
  statusLabel: string;
  finalConfirmedPrice?: number | string | null;
  deliveryDate?: string | null;
  deliveryDays?: number | string | null;
  quotedAt?: string | null;
  deadlineAt?: string | null;
  submittedAt?: string | null;
  closedAt?: string | null;
  quoteNotification?: BuyerQuoteNotification | null;
};

type PurchaseWorkbenchGroup = {
  id: string;
  projectLabel: string;
  orderLabel: string;
  label: string;
  ruleLabel: string;
  moldNo?: string;
  materialTypeLabel: string;
  rawOrderLabel: string;
  queryOrderNo?: string;
  requestNo?: string;
  requestKey?: string;
  externalOrderId?: string;
  erpOrderId?: string;
  groupNo?: string;
  supplierCode?: string;
  receiveSiteName?: string;
  receiveAddressSnapshot?: string;
  sourceOrderId?: string;
  deadlineLabel?: string;
  orderSupplierIds?: string[];
  dispatchIds?: string[];
  taskIds?: string[];
  progressLabel: string;
  completedCount: number;
  totalCount: number;
  progressPercent: number;
  statusLabel: string;
  statusTone: PurchaseWorkbenchStatusTone;
  supplierName?: string;
  candidateSupplierNames?: string[];
  supplierTasks?: PurchaseWorkbenchSupplierTask[];
  routeStatusLabel?: string;
  priceStatusLabel?: string;
  routeReason?: string;
  nextStepLabel: string;
  buyerTask?: BuyerProcurementTask;
  buyerTaskGroupKey?: string;
  buyerTaskGroupName?: string;
  details: PurchaseWorkbenchDetail[];
  contextLines: string[];
};

type PurchaseWorkbenchTaskComponent = {
  kind: Exclude<PurchaseWorkbenchAction, "materials">;
  title: string;
  statusLabel: string;
  summary: string;
  actionLabel: string;
  action: PurchaseWorkbenchAction;
  meta: Array<{ label: string; value: string }>;
};

type PurchaseWorkbenchOrderNode = {
  id: string;
  label: string;
  materialTypeLabels: string[];
  progressLabel: string;
  completedCount: number;
  totalCount: number;
  progressPercent: number;
  statusLabel: string;
  statusTone: PurchaseWorkbenchStatusTone;
  groups: PurchaseWorkbenchGroup[];
};

type PurchaseWorkbenchProjectNode = {
  id: string;
  label: string;
  progressLabel: string;
  completedCount: number;
  totalCount: number;
  progressPercent: number;
  statusLabel: string;
  statusTone: PurchaseWorkbenchStatusTone;
  orders: PurchaseWorkbenchOrderNode[];
};

type PurchaseWorkbenchSnapshot = {
  projects: PurchaseWorkbenchProjectNode[];
  followupCount: number;
  groupCount: number;
};

const BUYER_WORKBENCH_ROLE_KEYS = new Set([
  "purchase_user",
  "buyer",
  "purchaser",
  "purchase_staff",
  "entrust_purchaser",
  "entrust_purchase_user",
  "purchase_manager",
  "purchase_approver",
  "purchase_supervisor",
  "procurement_manager",
  "entrust_purchase_manager",
]);

type ConversationTimelineItem =
  | {
      kind: "message";
      key: string;
      seq: number;
      index: number;
      message: ChatMessage;
    }
  | {
      kind: "supplier-order";
      key: string;
      seq: number;
      index: number;
      order: ProcurementOrderAssignment;
    }
  | {
      kind: "buyer-quote";
      key: string;
      seq: number;
      index: number;
      notification: BuyerQuoteNotification;
    }
  | {
      kind: "buyer-task";
      key: string;
      seq: number;
      index: number;
      task: BuyerProcurementTask;
    };

type ReceiveSiteOption = {
  receiveSiteId?: number | string | null;
  receiveSiteName?: string | null;
  receiveSiteType?: string | null;
  receiveAddressSnapshot?: string | null;
};

type ReceiveSiteGroup = {
  targetGroupKey: string;
  groupName?: string | null;
  itemCount?: number;
  currentReceiveSite?: ReceiveSiteOption | null;
  receiveSiteOptions?: ReceiveSiteOption[];
};

type SupplierCandidate = {
  rank?: number;
  supplierId?: number | null;
  supplierName?: string | null;
  suggestedPrice?: number | string | null;
  deliveryDate?: string | null;
  deliveryDays?: number | string | null;
};

type SupplierGroupDetail = {
  index?: number;
  detailId?: number | string | null;
  materialName?: string | null;
  specification?: string | null;
  quantity?: number | string | null;
  unit?: string | null;
  receiveSiteName?: string | null;
  requiredDate?: string | null;
  remark?: string | null;
};

type SupplierPrompt = {
  groupId: number;
  groupName?: string | null;
  currentSupplier?: SupplierCandidate | null;
  suppliers?: SupplierCandidate[];
  groupDetails?: SupplierGroupDetail[];
  message?: string | null;
  requiresPrice?: boolean;
  suggestedPrice?: number | null;
  finalConfirmedPrice?: number | null;
  deliveryDate?: string | null;
};

const FIXED_RECEIVE_SITE_OPTIONS: ReceiveSiteOption[] = [
  {
    receiveSiteId: 1,
    receiveSiteName: "青岛",
    receiveSiteType: "factory",
    receiveAddressSnapshot: "青岛",
  },
  {
    receiveSiteId: 2,
    receiveSiteName: "江苏",
    receiveSiteType: "factory",
    receiveAddressSnapshot: "江苏",
  },
];

function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function getRecordList(value: unknown): Record<string, unknown>[] {
  if (!Array.isArray(value)) {
    return [];
  }
  return value.filter(
    (item): item is Record<string, unknown> =>
      Boolean(item) && typeof item === "object" && !Array.isArray(item),
  );
}

function supplierFollowupSessionsFromState(state: Record<string, unknown>) {
  return getRecordList(state.supplier_order_sessions).flatMap((session) => {
    if (typeof session.sessionId !== "string") {
      return [];
    }
    return [
      {
        sessionId: session.sessionId,
        title:
          typeof session.title === "string" && session.title.trim()
            ? session.title
            : "采购跟单",
        roleResidentKey:
          typeof session.roleResidentKey === "string" && session.roleResidentKey.trim()
            ? session.roleResidentKey
            : "supplier",
        conversationKind: "supplier_order" as const,
        hasUnread: session.hasUnread !== false,
        updatedAt: typeof session.updatedAt === "string" ? session.updatedAt : null,
      },
    ];
  });
}

function getNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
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
  if (typeof value === "string") {
    const text = value.trim();
    if (!text.startsWith("{")) {
      return null;
    }
    try {
      const parsed = JSON.parse(text) as unknown;
      return parsed && typeof parsed === "object" && !Array.isArray(parsed)
        ? (parsed as Record<string, unknown>)
        : null;
    } catch {
      return null;
    }
  }
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function getRecordArray(value: unknown): Record<string, unknown>[] {
  const source = (() => {
    if (typeof value === "string") {
      const text = value.trim();
      if (!text.startsWith("[")) {
        return [];
      }
      try {
        const parsed = JSON.parse(text) as unknown;
        return Array.isArray(parsed) ? parsed : [];
      } catch {
        return [];
      }
    }
    return Array.isArray(value) ? value : [];
  })();
  return source.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)));
}

function interactionValuePayload(value: unknown): Record<string, unknown> {
  if (value === null || value === undefined || value === "") {
    return {};
  }
  if (typeof value === "string") {
    try {
      const parsed = JSON.parse(value) as unknown;
      return getRecord(parsed) ?? { requestId: value };
    } catch {
      return { requestId: value };
    }
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return { requestId: value };
  }
  return getRecord(value) ?? {};
}

function interactionIdentity(interaction: InteractionRequest) {
  const values = getRecord(interaction.values) ?? {};
  const idempotencyKey = getString(values.idempotencyKey) ?? getString(values.idempotency_key);
  return [interaction.actionType ?? "unknown", interaction.id ?? "", idempotencyKey ?? ""].join(":");
}

function designImportInteractionIdempotencyKey(interaction: InteractionRequest) {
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

function completedDesignImportIdempotencyKeys(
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

type DesignUploadPreview = {
  id: string;
  idempotencyKey?: string | null;
  fileName: string;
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

type DesignUploadPreviewColumn = {
  key: string;
  label: string;
};

type DesignUploadTechRequirements = {
  requirements: string[];
  toleranceRows: Array<Record<string, unknown>>;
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
  item_code_full: "料号",
  itemCodeFull: "料号",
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

function textList(value: unknown) {
  return Array.isArray(value)
    ? value
        .map((item) => compactDisplayText(item) ?? (typeof item === "object" ? JSON.stringify(item) : ""))
        .filter((item) => item.trim().length > 0)
    : [];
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

function designUploadPreviewColumns(rows: Array<Record<string, unknown>>): DesignUploadPreviewColumn[] {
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

function designUploadRequirementLines(values: string[]) {
  return values.flatMap((value) =>
    value
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter(Boolean),
  );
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
    return [
      requirements.length > 0 ? `技术要求 ${requirements.length} 条` : "",
      toleranceTable.length > 0 ? `公差表 ${toleranceTable.length} 行` : "",
    ]
      .filter(Boolean)
      .join("；") || "技术要求";
  }
  return JSON.stringify(value);
}

function designUploadPreviewCellValue(value: unknown, columnKey: string) {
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

function stripGeneratedUploadPrefix(fileName: string) {
  return fileName.replace(
    /^(?:[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})_/i,
    "",
  );
}

function normalizeGeneratedUploadFilenames(content: string) {
  const generatedFileNamePattern =
    /\b(?:[0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})_([^\s，。]+?\.(?:xlsx|xls|csv))\b/gi;
  return content.replace(
    generatedFileNamePattern,
    "$1",
  );
}

function designUploadDisplayFileName(fileName: string | null | undefined) {
  return stripGeneratedUploadPrefix(fileName?.trim() || "设计上传文件") || "设计上传文件";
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
  return {
    id: idempotencyKey ?? [fileName, parseSessionId].filter(Boolean).join(":") ?? fileName,
    idempotencyKey,
    fileName,
    sheetTypeLabel: designUploadSheetTypeDisplay(state.sheetType ?? state.sheet_type ?? parseResult.sheetType ?? parseResult.sheet_type),
    statusLabel: designUploadStatusLabel(state, errors, missingItems),
    moldCode: firstCompactText([state, parseResult], ["moldCode", "mold_code"]),
    rowCount: previewRows.length,
    totalQuantityLabel: firstCompactText([state, parseResult], ["totalQuantity", "total_quantity"]),
    errorCount: errors.length,
    warningCount: warnings.length,
    missingCount: missingItems.length,
    techRequirements,
    columns: designUploadPreviewColumns(previewRows),
    rows: previewRows,
    errors,
    warnings,
    missingItems,
  };
}

function designUploadPreviewMap(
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

function designUploadPreviewForMessage(
  message: ChatMessage,
  previews: Map<string, DesignUploadPreview>,
) {
  if (message.role !== "assistant") {
    return null;
  }
  const key = message.interaction ? designImportInteractionIdempotencyKey(message.interaction) : null;
  return key ? previews.get(key) ?? null : null;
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

function DesignUploadFilePreview({ preview }: { preview: DesignUploadPreview }) {
  const visibleRows = preview.rows;
  const visibleColumns = preview.columns;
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
                      <td key={column.key}>{designUploadPreviewCellValue(row[column.key], column.key)}</td>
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
    </details>
  );
}

function isDesignApprovalTodoRow(row: Record<string, unknown>) {
  const canApprove = getBooleanLike(row.canDesignApprove ?? row.can_design_approve);
  if (canApprove !== null) {
    return canApprove;
  }
  const approvalStatus = plainText(row.approvalStatus ?? row.approval_status, "").trim().toLowerCase();
  return ["design_pending", "pending_design"].includes(approvalStatus);
}

function approvalTodoRows(value: unknown, profile: ApprovalProfile): ApprovalTodoRow[] {
  return getRecordArray(value).flatMap((row) => {
    if (profile === "design_manager" && !isDesignApprovalTodoRow(row)) {
      return [];
    }
    const requestId = row.requestId ?? row.id ?? row.businessId;
    if (requestId === null || requestId === undefined || requestId === "") {
      return [];
    }
    return [{
      requestId: String(requestId),
      requestNo: plainText(row.requestNo ?? row.businessNo ?? row.orderNo, `审批 ${requestId}`),
      title: plainText(row.title ?? row.moldCode ?? row.moldNo ?? row.applyUserName, ""),
      taskId:
        row.taskId === null || row.taskId === undefined || row.taskId === ""
          ? undefined
          : String(row.taskId),
      sourceMode:
        typeof row.sourceMode === "string" && row.sourceMode.trim()
          ? row.sourceMode
          : undefined,
    }];
  });
}

function currentApprovalInbox(
  sessionState: Record<string, unknown> | undefined,
  profile: ApprovalProfile | null,
) {
  if (!profile) {
    return null;
  }
  const state = getRecord(sessionState?.[approvalStateKey(profile)]);
  const rows = approvalTodoRows(state?.rows, profile);
  return {
    profile,
    label: approvalProfileLabel(profile),
    rows,
    total: getNumberLike(state?.total) ?? rows.length,
    updatedAt: getString(state?.updatedAt),
  };
}

function approvalOpenPayload(row: ApprovalTodoRow) {
  return {
    requestId: row.requestId,
    requestNo: row.requestNo,
    taskId: row.taskId,
    sourceMode: row.sourceMode,
  };
}

function normalizeMetrics(payload: Record<string, unknown>): MessageMetrics | undefined {
  const source = getRecord(payload.metrics) ?? payload;
  const hasMetrics =
    source === payload
      ? Boolean(
          source.model ||
            source.modelVersion ||
            source.model_version ||
            source.latencyMs ||
            source.latency_ms ||
            source.totalTokens ||
            source.total_tokens ||
            source.errorClass ||
            source.error_class,
        )
      : true;
  if (!hasMetrics) {
    return undefined;
  }
  return {
    model: getString(source.model),
    modelVersion: getString(source.modelVersion) ?? getString(source.model_version),
    latencyMs: getNumberLike(source.latencyMs ?? source.latency_ms),
    promptTokens: getNumberLike(source.promptTokens ?? source.prompt_tokens),
    completionTokens: getNumberLike(source.completionTokens ?? source.completion_tokens),
    totalTokens: getNumberLike(source.totalTokens ?? source.total_tokens),
    finishReason: getString(source.finishReason) ?? getString(source.finish_reason),
    errorClass: getString(source.errorClass) ?? getString(source.error_class),
  };
}

function normalizeUiActions(payload: Record<string, unknown>): UIAction[] {
  return getRecordArray(payload.uiActions ?? payload.ui_actions ?? payload.actions).map((action) => ({
    id: getString(action.id),
    label: getString(action.label),
    title: getString(action.title),
    description: getString(action.description),
    actionType: getString(action.actionType) ?? getString(action.action_type),
    riskLevel: getString(action.riskLevel) ?? getString(action.risk_level),
  }));
}

function normalizeMessageWidgets(payload: Record<string, unknown>): MessageWidget[] {
  return getRecordArray(payload.widgets ?? payload.messageWidgets ?? payload.message_widgets)
    .filter((widget) => {
      const type = getString(widget.type) ?? "";
      return (
        type !== "procurement.design_import.parse" &&
        type !== "procurement.design_manager_approval.list" &&
        type !== "procurement.purchase_manager_approval.list" &&
        type !== "procurement.design_manager_approval.result" &&
        type !== "procurement.purchase_manager_approval.result"
      );
    })
    .map((widget) => widget as MessageWidget);
}

function normalizeInteraction(payload: Record<string, unknown>): InteractionRequest | undefined {
  const source = getRecord(payload.interaction) ?? payload;
  if (!source.type && !source.title && !source.actionType && !source.action_type) {
    return undefined;
  }
  const actionType = getString(source.actionType) ?? getString(source.action_type);
  const interaction = {
    ...(source as InteractionRequest),
    actionType,
  };
  if (actionType === "procurement.design_import.confirm") {
    return {
      ...interaction,
      title: "提交采购申请",
      message: "确认后会提交到 ERP。",
      schema: [],
      submitLabel: "提交申请",
    };
  }
  if (actionType === "procurement.approval.detail.open") {
    return {
      ...interaction,
      title: "待审批订单",
      message: "",
      submitLabel: "查看详情",
    };
  }
  return interaction;
}

function isApprovalDetailWidget(widget: MessageWidget) {
  return (
    widget.type === "procurement.design_manager_approval.detail" ||
    widget.type === "procurement.purchase_manager_approval.detail"
  );
}

function isSilentApprovalDetailMessage(message: ChatMessage) {
  return (
    message.role === "assistant" &&
    !message.content.trim() &&
    message.interaction?.actionType === "procurement.approval.action" &&
    Boolean(message.widgets?.some(isApprovalDetailWidget))
  );
}

function approvalMessageProfile(message: ChatMessage) {
  const sources = [
    message.interaction?.id,
    message.interaction?.title,
    message.content,
    ...(message.widgets ?? []).map((widget) => widget.type ?? ""),
  ]
    .filter(Boolean)
    .join(" ");
  if (sources.includes("purchase_manager_approval") || sources.includes("采购主管")) {
    return "purchase_manager";
  }
  if (sources.includes("design_manager_approval") || sources.includes("设计主管")) {
    return "design_manager";
  }
  return "";
}

function isApprovalListMessage(message: ChatMessage) {
  const content = message.content.trim();
  return (
    message.role === "assistant" &&
    (message.interaction?.actionType === "procurement.approval.detail.open" ||
      /^已读取到\s+\d+\s+条(设计主管|采购主管)审批待办/.test(content) ||
      /^当前没有待处理的(设计主管|采购主管)审批待办。?$/.test(content))
  );
}

function isApprovalDetailMessage(message: ChatMessage) {
  const content = message.content.trim();
  return (
    message.role === "assistant" &&
    (Boolean(message.widgets?.some(isApprovalDetailWidget)) ||
      /^已(读取|打开)(设计主管|采购主管)审批详情/.test(content))
  );
}

function normalizeApprovalResultContent(content: string) {
  const value = content.trim();
  if (value === "设计主管审批已通过，下一步请进入采购主管审批会话继续处理。") {
    return "设计主管已通过。";
  }
  const purchaseMatch = value.match(/^采购主管审批已通过，并已接入采购员拆单任务：(.+?)。$/);
  if (purchaseMatch) {
    return `采购主管已通过：${purchaseMatch[1]}。`;
  }
  return content;
}

function compactApprovalMessages(messages: ChatMessage[]) {
  const latestDetailIds = new Map<string, string>();

  for (const message of messages) {
    const profile = approvalMessageProfile(message);
    if (!profile) {
      continue;
    }
    if (
      isApprovalDetailMessage(message) &&
      !message.content.trim() &&
      message.widgets?.some(isApprovalDetailWidget)
    ) {
      latestDetailIds.set(profile, message.id);
    }
  }

  return messages
    .filter((message) => {
      const profile = approvalMessageProfile(message);
      if (!profile) {
        return true;
      }
      if (isApprovalListMessage(message)) {
        return false;
      }
      if (isApprovalDetailMessage(message)) {
        return (
          !message.content.trim() &&
          latestDetailIds.get(profile) === message.id &&
          Boolean(message.widgets?.some(isApprovalDetailWidget))
        );
      }
      return true;
    })
    .map((message) => {
      if (isApprovalListMessage(message) || isApprovalDetailMessage(message)) {
        return {
          ...message,
          content: "",
        };
      }
      if (message.role === "assistant" && message.content) {
        return { ...message, content: normalizeApprovalResultContent(message.content) };
      }
      return message;
    })
    .filter((message) => {
      return Boolean(
        message.content.trim() ||
          message.interaction ||
          (message.widgets && message.widgets.length > 0) ||
          (message.uiActions && message.uiActions.length > 0) ||
          message.reasoningContent,
      );
    });
}

function normalizeDesignImportAssistantContent(content: string) {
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

function assistantContent(payload: Record<string, unknown>) {
  return normalizeDesignImportAssistantContent(getString(payload.content) ?? "");
}

function getReceiveSiteOptions(value: unknown): ReceiveSiteOption[] {
  if (!Array.isArray(value)) {
    return FIXED_RECEIVE_SITE_OPTIONS;
  }
  const options = value.filter(
    (item): item is ReceiveSiteOption =>
      Boolean(item) && typeof item === "object" && Boolean((item as ReceiveSiteOption).receiveSiteName),
  );
  return options.length > 0 ? options : FIXED_RECEIVE_SITE_OPTIONS;
}

function getReceiveSiteGroups(payload: Record<string, unknown>): ReceiveSiteGroup[] {
  // 后端载荷中同一分组可能包含多行，前端合并后每个目标分组只渲染
  // 一个决策控件。
  const groups = payload.groups;
  if (!Array.isArray(groups)) {
    return [];
  }
  const uniqueGroups = new Map<string, ReceiveSiteGroup>();
  groups
    .filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === "object")
    .forEach((item, index) => {
      const targetGroupKey = getString(item.targetGroupKey) ?? `group-${index + 1}`;
      const existing = uniqueGroups.get(targetGroupKey);
      uniqueGroups.set(targetGroupKey, {
        targetGroupKey,
        groupName: existing?.groupName ?? getString(item.groupName),
        itemCount: (existing?.itemCount ?? 0) + (getNumber(item.itemCount) ?? 0),
        currentReceiveSite:
          existing?.currentReceiveSite ??
          (item.currentReceiveSite && typeof item.currentReceiveSite === "object"
            ? (item.currentReceiveSite as ReceiveSiteOption)
            : null),
        receiveSiteOptions: existing?.receiveSiteOptions ?? getReceiveSiteOptions(item.receiveSiteOptions),
      });
    });
  return Array.from(uniqueGroups.values());
}

function getSupplierPrompt(payload: Record<string, unknown>): SupplierPrompt | null {
  const groupId = getNumber(payload.groupId);
  if (groupId === null) {
    return null;
  }
  const fallbackSupplier =
    payload.supplierId || payload.supplierName
      ? {
          supplierId: getNumber(payload.supplierId),
          supplierName: getString(payload.supplierName),
        }
      : null;
  const currentSupplier =
    payload.currentSupplier && typeof payload.currentSupplier === "object"
      ? (payload.currentSupplier as SupplierCandidate)
      : fallbackSupplier;
  const rawDetails = Array.isArray(payload.groupDetails) ? payload.groupDetails : payload.details;
  return {
    groupId,
    groupName: getString(payload.groupName),
    currentSupplier,
    suppliers: Array.isArray(payload.suppliers)
      ? (payload.suppliers.filter(
          (supplier): supplier is SupplierCandidate => Boolean(supplier) && typeof supplier === "object",
        ) as SupplierCandidate[])
      : currentSupplier
        ? [currentSupplier]
        : [],
    groupDetails: Array.isArray(rawDetails)
      ? (rawDetails.filter(
          (detail): detail is SupplierGroupDetail => Boolean(detail) && typeof detail === "object",
        ) as SupplierGroupDetail[])
      : [],
    message: getString(payload.message) ?? getString(payload.question),
    requiresPrice: getBoolean(payload.requiresPrice) ?? true,
    suggestedPrice: getNumberLike(payload.suggestedPrice),
    finalConfirmedPrice: getNumberLike(payload.finalConfirmedPrice),
    deliveryDate:
      getString(payload.deliveryDate) ??
      getString(payload.deliveryDueAt) ??
      getString(payload.expectedDate) ??
      (currentSupplier as SupplierCandidate | null)?.deliveryDate ??
      null,
  };
}

function latestReceiveSitePrompt(events: StandardEvent[]): ReceiveSiteGroup[] {
  // 提示由事件日志推导。后续提交、完成或失败事件会清理旧提示，
  // 避免刷新后重新打开已完成的决策。
  let groups: ReceiveSiteGroup[] = [];
  for (const event of events) {
    if (event.type === "workflow.procurement.receive_site_required") {
      groups = getReceiveSiteGroups(event.payload);
    }
    if (
      event.type === "workflow.procurement.receive_site_submitted" ||
      event.type === "workflow.procurement.completed" ||
      event.type === "workflow.procurement.failed"
    ) {
      groups = [];
    }
  }
  return groups;
}

function latestSupplierPrompt(events: StandardEvent[]): SupplierPrompt | null {
  let prompt: SupplierPrompt | null = null;
  for (const event of events) {
    if (event.type === "workflow.procurement.supplier_inquiry_sent") {
      prompt = getSupplierPrompt(event.payload);
    }
    if (
      event.type === "workflow.procurement.supplier_response_submitted" ||
      event.type === "workflow.procurement.completed" ||
      event.type === "workflow.procurement.failed"
    ) {
      prompt = null;
    }
  }
  return prompt;
}

function getSupplierOrderSession(
  sessionState: Record<string, unknown> | undefined,
): ProcurementOrderAssignment | null {
  const value = sessionState?.supplier_order ?? sessionState?.supplierOrder;
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return null;
  }
  const record = value as Record<string, unknown>;
  return typeof record.id === "string" && record.id.trim() ? (record as ProcurementOrderAssignment) : null;
}

const SUPPLIER_ORDER_DELIVERY_KEYS = [
  "deliveryDate",
  "delivery_date",
  "deliveryDueAt",
  "delivery_due_at",
  "expectedDate",
  "expected_date",
  "requiredDeliveryDate",
  "required_delivery_date",
] as const;

function firstSupplierOrderDeliveryValue(record: Record<string, unknown> | null | undefined): string | null {
  if (!record) {
    return null;
  }
  for (const key of SUPPLIER_ORDER_DELIVERY_KEYS) {
    const value = getString(record[key]);
    if (value) {
      return value;
    }
  }
  return null;
}

function supplierOrderDeliveryDate(order: ProcurementOrderAssignment | null | undefined): string | null {
  if (!order) {
    return null;
  }
  const orderPayload = order.order?.payload && typeof order.order.payload === "object"
    ? (order.order.payload as Record<string, unknown>)
    : {};
  const assignmentAwardPayload = order.payload.awardPayload && typeof order.payload.awardPayload === "object"
    ? (order.payload.awardPayload as Record<string, unknown>)
    : {};
  const orderAwardPayload = orderPayload.awardPayload && typeof orderPayload.awardPayload === "object"
    ? (orderPayload.awardPayload as Record<string, unknown>)
    : {};
  const erpPayload = orderPayload.erpPayload && typeof orderPayload.erpPayload === "object"
    ? (orderPayload.erpPayload as Record<string, unknown>)
    : {};
  return (
    firstSupplierOrderDeliveryValue(order.payload) ??
    firstSupplierOrderDeliveryValue(assignmentAwardPayload) ??
    firstSupplierOrderDeliveryValue(orderPayload) ??
    firstSupplierOrderDeliveryValue(orderAwardPayload) ??
    firstSupplierOrderDeliveryValue(erpPayload)
  );
}

function getSupplierResidentOrderTimelineItems(
  sessionState: Record<string, unknown> | undefined,
  events: StandardEvent[],
): SupplierOrderTimelineItem[] {
  const stateById = new Map<string, ProcurementOrderAssignment>();
  const stateOrders = sessionState?.supplier_orders;
  if (Array.isArray(stateOrders)) {
    stateOrders.forEach((item) => {
      if (item && typeof item === "object" && !Array.isArray(item)) {
        const order = item as ProcurementOrderAssignment;
        if (typeof order.id === "string") {
          stateById.set(order.id, order);
        }
      }
    });
  }

  const byId = new Map<string, SupplierOrderTimelineItem>();
  for (const event of events) {
    if (event.type !== "workflow.supplier.order_received") {
      continue;
    }
    const assignment = event.payload.assignment;
    if (assignment && typeof assignment === "object" && !Array.isArray(assignment)) {
      const eventOrder = assignment as ProcurementOrderAssignment;
      if (typeof eventOrder.id === "string") {
        byId.set(eventOrder.id, {
          id: eventOrder.id,
          order: stateById.get(eventOrder.id) ?? eventOrder,
          seq: event.seq,
        });
      }
    }
  }

  let fallbackSeq = Number.MAX_SAFE_INTEGER - 10_000;
  for (const [id, order] of stateById.entries()) {
    if (!byId.has(id)) {
      byId.set(id, {
        id,
        order,
        seq: fallbackSeq++,
      });
    }
  }

  return Array.from(byId.values()).sort((left, right) => left.seq - right.seq);
}

function prioritizeSupplierOrderItems(
  items: SupplierOrderTimelineItem[],
  supplierOrderId: string,
): SupplierOrderTimelineItem[] {
  const targetId = supplierOrderId.trim();
  if (!targetId) {
    return items;
  }
  const firstSeq = items.reduce((min, item) => Math.min(min, item.seq), Number.MAX_SAFE_INTEGER);
  return items.map((item) =>
    item.id === targetId ? { ...item, seq: firstSeq - 1 } : item,
  ).sort((left, right) => {
    if (left.id === targetId && right.id !== targetId) {
      return -1;
    }
    if (right.id === targetId && left.id !== targetId) {
      return 1;
    }
    return left.seq - right.seq;
  });
}

function getBuyerQuoteTimelineItems(
  sessionState: Record<string, unknown> | undefined,
  events: StandardEvent[],
): BuyerQuoteTimelineItem[] {
  const stateById = new Map<string, BuyerQuoteNotification>();
  const stateNotifications = sessionState?.buyer_quote_notifications;
  if (Array.isArray(stateNotifications)) {
    stateNotifications.forEach((item) => {
      if (item && typeof item === "object" && !Array.isArray(item)) {
        const notification = item as BuyerQuoteNotification;
        if (typeof notification.id === "string") {
          stateById.set(notification.id, notification);
        }
      }
    });
  }

  const byId = new Map<string, BuyerQuoteTimelineItem>();
  for (const event of events) {
    if (event.type !== "workflow.buyer.quote_received") {
      continue;
    }
    const notification = event.payload.notification;
    if (notification && typeof notification === "object" && !Array.isArray(notification)) {
      const eventNotification = notification as BuyerQuoteNotification;
      if (typeof eventNotification.id === "string") {
        byId.set(eventNotification.id, {
          id: eventNotification.id,
          notification: stateById.get(eventNotification.id) ?? eventNotification,
          seq: event.seq,
        });
      }
    }
  }

  let fallbackSeq = Number.MAX_SAFE_INTEGER - 8_000;
  for (const [id, notification] of stateById.entries()) {
    if (!byId.has(id)) {
      byId.set(id, {
        id,
        notification,
        seq: fallbackSeq++,
      });
    }
  }

  return Array.from(byId.values()).sort((left, right) => left.seq - right.seq);
}

function getBuyerProcurementTaskTimelineItems(
  sessionState: Record<string, unknown> | undefined,
): BuyerProcurementTaskTimelineItem[] {
  const stateTasks = sessionState?.buyer_procurement_tasks;
  const items: BuyerProcurementTaskTimelineItem[] = [];
  if (Array.isArray(stateTasks)) {
    stateTasks.forEach((item, index) => {
      if (item && typeof item === "object" && !Array.isArray(item)) {
        const task = item as BuyerProcurementTask;
        if (typeof task.id === "string" && isVisibleBuyerProcurementTask(task)) {
          items.push({
            id: task.id,
            task,
            seq: Number.MAX_SAFE_INTEGER - 7_000 + index,
          });
        }
      }
    });
  }
  return items;
}

function buildTimelineItems(
  messages: ChatMessage[],
  supplierOrderSession: ProcurementOrderAssignment | null,
  supplierOrderItems: SupplierOrderTimelineItem[],
  buyerQuoteItems: BuyerQuoteTimelineItem[],
  buyerTaskItems: BuyerProcurementTaskTimelineItem[],
): ConversationTimelineItem[] {
  const items: ConversationTimelineItem[] = messages.map((message, index) => ({
    kind: "message",
    key: `message:${message.id}`,
    seq: message.seq ?? Number.MAX_SAFE_INTEGER - 20_000 + index,
    index,
    message,
  }));
  const orders = supplierOrderSession
    ? [
        {
          id: supplierOrderSession.id,
          order: supplierOrderSession,
          seq: Number.MAX_SAFE_INTEGER - 9_000,
        },
      ]
    : supplierOrderItems;
  orders.forEach((item, index) => {
    items.push({
      kind: "supplier-order",
      key: `supplier-order:${item.id}`,
      seq: item.seq,
      index,
      order: item.order,
    });
  });
  buyerQuoteItems.forEach((item, index) => {
    items.push({
      kind: "buyer-quote",
      key: `buyer-quote:${item.id}`,
      seq: item.seq,
      index,
      notification: item.notification,
    });
  });
  buyerTaskItems.forEach((item, index) => {
    items.push({
      kind: "buyer-task",
      key: `buyer-task:${item.id}`,
      seq: item.seq,
      index,
      task: item.task,
    });
  });
  return items.sort((left, right) => {
    if (left.seq !== right.seq) {
      return left.seq - right.seq;
    }
    if (left.kind === right.kind) {
      return left.index - right.index;
    }
    return left.kind === "message" ? -1 : 1;
  });
}

function buildEventMessages(events: StandardEvent[], settings: LocalSettings): ChatMessage[] {
  const messages: ChatMessage[] = [
    {
      id: "assistant:welcome",
      seq: -20_000,
      role: "assistant",
      content: localizeGeneratedMessage(
        settings,
        "已进入当前会话。直接输入问题或想聊的内容即可。",
        "You are in the current session. Type a message to start chatting.",
      ),
      meta: settings.language === "en-US" ? "AI" : "AI助手",
    },
  ];
  const streamIndexes = new Map<string, number>();
  const assistantMeta = settings.language === "en-US" ? "AI" : "AI助手";
  const userMeta = settings.language === "en-US" ? "You" : "你";

  function upsertAssistantStream(id: string, patch: Partial<ChatMessage>, seq: number) {
    const index = streamIndexes.get(id);
    if (index === undefined) {
      streamIndexes.set(id, messages.length);
      messages.push({
        id: `assistant:stream:${id}:${seq}`,
        seq,
        role: "assistant",
        content: patch.content ?? "",
        meta: assistantMeta,
        streaming: patch.streaming,
        reasoningContent: patch.reasoningContent,
        metrics: patch.metrics,
        uiActions: patch.uiActions,
        widgets: patch.widgets,
        interaction: patch.interaction,
      });
      return;
    }
    const current = messages[index];
    messages[index] = {
      ...current,
      seq: current.seq ?? seq,
      content: patch.content ?? current.content,
      meta: patch.meta ?? current.meta,
      streaming: patch.streaming ?? current.streaming,
      reasoningContent: patch.reasoningContent ?? current.reasoningContent,
      metrics: patch.metrics ? { ...current.metrics, ...patch.metrics } : current.metrics,
      uiActions: patch.uiActions && patch.uiActions.length > 0 ? patch.uiActions : current.uiActions,
      widgets: patch.widgets && patch.widgets.length > 0 ? patch.widgets : current.widgets,
      interaction: patch.interaction ?? current.interaction,
    };
  }

  for (const event of events) {
    if (event.type === "message.assistant.started") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      upsertAssistantStream(id, { content: assistantContent(event.payload), streaming: true }, event.seq);
    }

    if (event.type === "message.assistant.delta") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      const content = getString(event.payload.content);
      const delta = getString(event.payload.delta) ?? "";
      const index = streamIndexes.get(id);
      const previous = index === undefined ? "" : messages[index].content;
      const nextContent = content ?? `${previous}${delta}`;
      upsertAssistantStream(
        id,
        { content: normalizeDesignImportAssistantContent(nextContent), streaming: true },
        event.seq,
      );
    }

    if (event.type === "message.assistant.reasoning_delta") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      const content = getString(event.payload.content);
      const delta = getString(event.payload.delta) ?? "";
      const index = streamIndexes.get(id);
      const previous = index === undefined ? "" : messages[index].reasoningContent ?? "";
      upsertAssistantStream(
        id,
        { reasoningContent: content ?? `${previous}${delta}`, streaming: true },
        event.seq,
      );
    }

    if (event.type === "message.assistant.metrics") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      upsertAssistantStream(id, { metrics: normalizeMetrics(event.payload) }, event.seq);
    }

    if (event.type === "message.assistant.ui_actions") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      upsertAssistantStream(id, { uiActions: normalizeUiActions(event.payload) }, event.seq);
    }

    if (event.type === "message.assistant.interaction_requested") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      upsertAssistantStream(id, { interaction: normalizeInteraction(event.payload) }, event.seq);
    }

    if (event.type === "message.assistant.completed") {
      const id = getString(event.payload.id) ?? `stream-${event.seq}`;
      upsertAssistantStream(
        id,
        {
          content: assistantContent(event.payload),
          reasoningContent:
            getString(event.payload.reasoningContent) ??
            getString(event.payload.reasoning_content) ??
            undefined,
          metrics: normalizeMetrics(event.payload),
          widgets: normalizeMessageWidgets(event.payload),
          streaming: false,
        },
        event.seq,
      );
    }

    if (event.type === "message.user.created" || event.type === "message.assistant.created") {
      const role = event.type === "message.user.created" ? "user" : "assistant";
      const id = getString(event.payload.id);
      if (role === "assistant" && id && streamIndexes.has(id)) {
        upsertAssistantStream(
          id,
          {
            content: assistantContent(event.payload),
            reasoningContent:
              getString(event.payload.reasoningContent) ??
              getString(event.payload.reasoning_content) ??
              undefined,
            metrics: normalizeMetrics(event.payload),
            uiActions: normalizeUiActions(event.payload),
            widgets: normalizeMessageWidgets(event.payload),
            interaction: normalizeInteraction(event.payload),
            streaming: false,
          },
          event.seq,
        );
      } else {
        messages.push({
          id: `${role}:event:${event.seq}`,
          seq: event.seq,
          role,
          content:
            role === "assistant"
              ? assistantContent(event.payload)
              : getString(event.payload.content) ?? "",
          meta: role === "user" ? userMeta : assistantMeta,
          reasoningContent:
            role === "assistant"
              ? getString(event.payload.reasoningContent) ??
                getString(event.payload.reasoning_content) ??
                undefined
              : undefined,
          metrics: role === "assistant" ? normalizeMetrics(event.payload) : undefined,
          uiActions: role === "assistant" ? normalizeUiActions(event.payload) : undefined,
          widgets: role === "assistant" ? normalizeMessageWidgets(event.payload) : undefined,
          interaction: role === "assistant" ? normalizeInteraction(event.payload) : undefined,
        });
      }
    }
  }

  return messages;
}

function formatDateTime(value: unknown) {
  const raw = getString(value);
  if (!raw) {
    return "-";
  }
  const date = new Date(raw);
  if (Number.isNaN(date.getTime())) {
    return raw;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
}

function formatDateOnly(value: unknown) {
  const raw = getString(value);
  if (!raw) {
    return null;
  }
  const text = raw.trim();
  const direct = text.match(/(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})/);
  if (direct) {
    const [, year, month, day] = direct;
    return `${year}-${month.padStart(2, "0")}-${day.padStart(2, "0")}`;
  }
  const date = new Date(text);
  if (Number.isNaN(date.getTime())) {
    return text;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  })
    .format(date)
    .replace(/\//g, "-");
}

function formatNumber(value: unknown) {
  const parsed = getNumberLike(value);
  if (parsed === null) {
    return "-";
  }
  return new Intl.NumberFormat("zh-CN", {
    maximumFractionDigits: 2,
  }).format(parsed);
}

function plainText(value: unknown, fallback = "-") {
  if (value === null || value === undefined || value === "") {
    return fallback;
  }
  return String(value);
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

function firstPositiveNumber(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): number | null {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const value = getNumberLike(record[key]);
      if (value !== null && value >= 0) {
        return value;
      }
    }
  }
  return null;
}

function firstStrictPositiveNumber(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): number | null {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const value = getNumberLike(record[key]);
      if (value !== null && value > 0) {
        return value;
      }
    }
  }
  return null;
}

function sumFirstNumberByRow(rows: Record<string, unknown>[], keys: string[]) {
  let total = 0;
  let matched = false;
  for (const row of rows) {
    for (const key of keys) {
      const value = getNumberLike(row[key]);
      if (value !== null && value >= 0) {
        total += value;
        matched = true;
        break;
      }
    }
  }
  return matched ? total : null;
}

function purchaseWorkbenchProgressTotal(
  records: Array<Record<string, unknown> | null | undefined>,
  details: Record<string, unknown>[],
  fallbackCount: number,
) {
  return (
    firstStrictPositiveNumber(records, PURCHASE_WORKBENCH_TOTAL_QUANTITY_KEYS) ??
    sumFirstNumberByRow(details, PURCHASE_WORKBENCH_TOTAL_QUANTITY_KEYS) ??
    fallbackCount
  );
}

function purchaseWorkbenchDeliveredTotal(
  records: Array<Record<string, unknown> | null | undefined>,
  details: Record<string, unknown>[],
) {
  return (
    sumFirstNumberByRow(details, PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS) ??
    firstPositiveNumber(records, PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS)
  );
}

function purchaseWorkbenchDetailIdentity(row: Record<string, unknown>) {
  const explicitId = firstCompactText(
    [row],
    [
      "orderDetailId",
      "order_detail_id",
      "purchaseOrderDetailId",
      "purchase_order_detail_id",
      "requestDetailId",
      "request_detail_id",
      "detailId",
      "detail_id",
      "id",
    ],
  );
  if (explicitId) {
    return `id:${explicitId}`;
  }
  return purchaseWorkbenchDetailWeakIdentity(row);
}

function purchaseWorkbenchDetailWeakIdentity(row: Record<string, unknown>) {
  return [
    "fallback",
    firstCompactText(
      [row],
      ["rowIndex", "row_index", "sourceRow", "source_row", "lineNo", "line_no", "seq", "sequence", "index"],
    ) ?? "",
    firstCompactText(
      [row],
      [
        "partNo",
        "part_no",
        "boardPartCode",
        "board_part_code",
        "materialNo",
        "material_no",
        "itemCode",
        "item_code",
        "item_code_full",
        "code",
      ],
    ) ?? "",
    firstCompactText([row], ["materialName", "material_name", "partName", "part_name", "itemName", "name"]) ?? "",
    firstCompactText([row], ["specification", "specificationText", "specification_text", "spec"]) ?? "",
    firstCompactText([row], ["quantity", "qty", "orderQuantity", "order_quantity"]) ?? "",
  ].join(":");
}

function purchaseWorkbenchDetailCompleteness(row: Record<string, unknown>) {
  return [
    "orderDetailId",
    "purchaseOrderDetailId",
    "requestDetailId",
    "request_detail_id",
    "detailId",
    "detail_id",
    "partNo",
    "part_no",
    "boardPartCode",
    "board_part_code",
    "materialNo",
    "material_no",
    "itemCode",
    "item_code",
    "item_code_full",
    "code",
    "moldNo",
    "mold_no",
    "receiveSiteName",
    "receive_site_name",
    "deliveryStatus",
    "delivery_status",
    "deliveredQuantity",
    "delivered_quantity",
    "receivedQty",
    "received_qty",
  ].reduce((score, key) => score + (compactDisplayText(row[key]) ? 1 : 0), 0);
}

function dedupePurchaseWorkbenchDetails(rows: Record<string, unknown>[]) {
  const byKey = new Map<string, Record<string, unknown>>();
  const weakKeyToKey = new Map<string, string>();
  for (const row of rows) {
    const key = purchaseWorkbenchDetailIdentity(row);
    const weakKey = purchaseWorkbenchDetailWeakIdentity(row);
    const targetKey = byKey.has(key) ? key : weakKeyToKey.get(weakKey) ?? key;
    const current = byKey.get(targetKey);
    if (!current || purchaseWorkbenchDetailCompleteness(row) > purchaseWorkbenchDetailCompleteness(current)) {
      byKey.set(targetKey, row);
    }
    weakKeyToKey.set(weakKey, targetKey);
  }
  return Array.from(byKey.values());
}

function expandPurchaseWorkbenchRecords(records: Array<Record<string, unknown> | null | undefined>) {
  const result: Record<string, unknown>[] = [];
  const pushRecord = (record: Record<string, unknown> | null | undefined) => {
    if (record && !result.includes(record)) {
      result.push(record);
    }
  };
  for (const record of records) {
    pushRecord(record);
    const payload = getRecord(record?.payload);
    const erpPayload = getRecord(record?.erpPayload);
    const erpProgress = getRecord(record?.erpProgress);
    pushRecord(payload);
    pushRecord(erpPayload);
    pushRecord(erpProgress);
    pushRecord(getRecord(record?.group));
    pushRecord(getRecord(payload?.group));
    pushRecord(getRecord(erpPayload?.group));
    pushRecord(getRecord(payload?.erpProgress));
    pushRecord(getRecord(erpPayload?.erpProgress));
    pushRecord(getRecord(erpPayload?.progressSnapshot));
    pushRecord(getRecord(erpPayload?.payload));
    pushRecord(getRecord(record?.buyerTask));
    pushRecord(getRecord(payload?.buyerTask));
    pushRecord(getRecord(erpPayload?.buyerTask));
    pushRecord(getRecord(record?.publishPayload));
    pushRecord(getRecord(payload?.publishPayload));
    pushRecord(getRecord(erpPayload?.publishPayload));
    pushRecord(getRecord(record?.erpRoutePreview));
    pushRecord(getRecord(record?.routePreview));
    pushRecord(getRecord(payload?.erpRoutePreview));
    pushRecord(getRecord(payload?.routePreview));
    pushRecord(getRecord(erpPayload?.erpRoutePreview));
    pushRecord(getRecord(erpPayload?.routePreview));
  }
  return result;
}

function detailRowsFromRecord(record: Record<string, unknown> | null | undefined): Record<string, unknown>[] {
  if (!record) {
    return [];
  }
  const erpPayload = getRecord(record.erpPayload);
  const erpProgress = getRecord(record.erpProgress);
  const erpSnapshot = getRecord(erpPayload?.progressSnapshot);
  const nestedErpProgress = getRecord(erpPayload?.erpProgress);
  const records = [
    erpProgress,
    erpSnapshot,
    nestedErpProgress,
    erpPayload,
    record,
    getRecord(record.payload),
  ].filter(
    (item): item is Record<string, unknown> => Boolean(item),
  );
  for (const source of records) {
    for (const key of ["details", "items", "rows", "materialRows", "pendingDetails", "detailList"]) {
      const rows = getRecordArray(source[key]);
      if (rows.length > 0) {
        return dedupePurchaseWorkbenchDetails(rows);
      }
    }
  }
  return [];
}

const PURCHASE_WORKBENCH_MOLD_KEYS = [
  "moldNo",
  "mold_no",
  "moldCode",
  "mold_code",
  "mouldNo",
  "mould_no",
  "mouldCode",
  "mould_code",
  "projectNo",
  "project_no",
  "projectCode",
  "project_code",
];

const PURCHASE_WORKBENCH_MATERIAL_TYPE_KEYS = [
  "bizType",
  "biz_type",
  "sheetType",
  "sheet_type",
  "sourceType",
  "source_type",
  "materialType",
  "material_type",
  "materialTypeLabel",
  "material_type_label",
  "procurementCategory",
  "procurement_category",
  "materialCategory",
  "material_category",
  "itemCategory",
  "item_category",
  "productCategory",
  "product_category",
  "categoryType",
  "category_type",
  "groupKey",
  "group_key",
  "type",
];

const PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS = [
  "categoryName",
  "category_name",
  "legacyCategoryName",
  "legacy_category_name",
  "ruleCategory",
  "rule_category",
  "splitRuleCategory",
  "split_rule_category",
  "splitType",
  "split_type",
  "splitCategory",
  "split_category",
  "matchKeyword",
  "match_keyword",
];

const PURCHASE_WORKBENCH_GROUP_TITLE_KEYS = [
  "erpSplitGroupNo",
  "erp_split_group_no",
  "splitGroupNo",
  "split_group_no",
  "groupNo",
  "group_no",
  "groupName",
  "group_name",
];

const PURCHASE_WORKBENCH_GROUP_IDENTITY_KEYS = [
  "groupKey",
  "group_key",
  "erpGroupKey",
  "erp_group_key",
  "erpSplitGroupId",
  "erp_split_group_id",
  "erpGroupId",
  "erp_group_id",
  "groupId",
  "group_id",
  "erpSplitGroupNo",
  "erp_split_group_no",
  "groupNo",
  "group_no",
  "groupName",
  "group_name",
];

const PURCHASE_WORKBENCH_RECEIVE_SITE_KEYS = [
  "receiveSiteName",
  "receive_site_name",
  "receiveAddressSnapshot",
  "receive_address_snapshot",
  "warehouseName",
  "warehouse_name",
  "deliveryAddress",
  "delivery_address",
  "address",
];

const PURCHASE_WORKBENCH_ROUTE_STATUS_KEYS = [
  "routeStatus",
  "route_status",
  "decisionRouteStatus",
  "decision_route_status",
];

const PURCHASE_WORKBENCH_ROUTE_REASON_KEYS = [
  "routeReason",
  "route_reason",
  "decisionReason",
  "decision_reason",
  "reason",
];

const PURCHASE_WORKBENCH_PRICE_STATUS_KEYS = [
  "priceStatus",
  "price_status",
  "pricingStatus",
  "pricing_status",
];

const PURCHASE_WORKBENCH_DISPATCH_QUOTE_KEYS = [
  "shouldDispatchQuote",
  "should_dispatch_quote",
  "requiresQuote",
  "requires_quote",
  "requiresPrice",
  "requires_price",
];

const PURCHASE_WORKBENCH_STATUS_KEYS = [
  "purchaseStatusLabel",
  "purchase_status_label",
  "purchaseStatus",
  "purchase_status",
  "procurementStatusLabel",
  "procurement_status_label",
  "procurementStatus",
  "procurement_status",
  "orderStatusLabel",
  "order_status_label",
  "orderStatus",
  "order_status",
  "statusLabel",
  "status_label",
  "status",
];

const PURCHASE_WORKBENCH_EXPLICIT_STATUS_KEYS = PURCHASE_WORKBENCH_STATUS_KEYS.filter(
  (key) => !["status", "status_label", "statusLabel"].includes(key),
);

const PURCHASE_WORKBENCH_WAREHOUSE_STATUS_KEYS = [
  "warehouseStatusLabel",
  "warehouse_status_label",
  "warehouseStatus",
  "warehouse_status",
  "inventoryStatusLabel",
  "inventory_status_label",
  "inventoryStatus",
  "inventory_status",
  "inboundStatusLabel",
  "inbound_status_label",
  "inboundStatus",
  "inbound_status",
  "allocationStatusLabel",
  "allocation_status_label",
  "allocationStatus",
  "allocation_status",
  "stockStatusLabel",
  "stock_status_label",
  "stockStatus",
  "stock_status",
  "checkStatusLabel",
  "check_status_label",
  "checkStatus",
  "check_status",
  "qualityStatusLabel",
  "quality_status_label",
  "qualityStatus",
  "quality_status",
];

const PURCHASE_WORKBENCH_INBOUND_STATUS_KEYS = [
  "inboundStatusLabel",
  "inbound_status_label",
  "inboundStatus",
  "inbound_status",
  "stockInStatusLabel",
  "stock_in_status_label",
  "stockInStatus",
  "stock_in_status",
  "receiptStatusLabel",
  "receipt_status_label",
  "receiptStatus",
  "receipt_status",
];

const PURCHASE_WORKBENCH_ARRIVAL_STATUS_KEYS = [
  "arrivalStatusLabel",
  "arrival_status_label",
  "arrivalStatus",
  "arrival_status",
  "receiveStatusLabel",
  "receive_status_label",
  "receiveStatus",
  "receive_status",
];

const PURCHASE_WORKBENCH_DELIVERY_STATUS_KEYS = [
  "deliveryStatusLabel",
  "delivery_status_label",
  "deliveryStatus",
  "delivery_status",
  "shipmentStatusLabel",
  "shipment_status_label",
  "shipmentStatus",
  "shipment_status",
  "planStatusLabel",
  "plan_status_label",
  "planStatus",
  "plan_status",
];

const PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS = [
  "inboundQuantity",
  "inbound_quantity",
  "inboundQty",
  "inbound_qty",
  "stockInQuantity",
  "stock_in_quantity",
  "receivedQuantity",
  "received_quantity",
  "receivedQty",
  "received_qty",
  "receiptQuantity",
  "receipt_quantity",
  "actualInboundQuantity",
  "actual_inbound_quantity",
];

const PURCHASE_WORKBENCH_ARRIVAL_QUANTITY_KEYS = [
  "arrivalQuantity",
  "arrival_quantity",
  "arrivedQuantity",
  "arrived_quantity",
  "arrivalConfirmedQty",
  "arrival_confirmed_qty",
  "confirmedArrivalQty",
  "confirmed_arrival_qty",
  "confirmedArrivalQuantity",
  "confirmed_arrival_quantity",
];

const PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS = [
  "deliveryQty",
  "delivery_qty",
  "deliveryQuantity",
  "delivery_quantity",
  "deliveredQuantity",
  "delivered_quantity",
  "shipmentQuantity",
  "shipment_quantity",
  "shippedQuantity",
  "shipped_quantity",
];

const PURCHASE_WORKBENCH_TOTAL_QUANTITY_KEYS = [
  "totalQuantity",
  "total_quantity",
  "orderQuantity",
  "order_quantity",
  "purchaseQuantity",
  "purchase_quantity",
  "requiredQuantity",
  "required_quantity",
  "demandQuantity",
  "demand_quantity",
  "quantity",
  "qty",
];

const PURCHASE_WORKBENCH_DEADLINE_KEYS = [
  "expectedDate",
  "expected_date",
  "latestExpectedDate",
  "latest_expected_date",
  "expectedArrivalDate",
  "expected_arrival_date",
  "estimatedArrivalDate",
  "estimated_arrival_date",
  "deliveryDate",
  "delivery_date",
  "plannedDeliveryDate",
  "planned_delivery_date",
  "requiredDeliveryDate",
  "required_delivery_date",
  "deliveryDeadline",
  "delivery_deadline",
  "deadlineAt",
  "deadline_at",
  "dueDate",
  "due_date",
  "expectedArrivalTime",
  "expected_arrival_time",
  "estimatedArrivalTime",
  "estimated_arrival_time",
  "arrivalEta",
  "arrival_eta",
];

const PURCHASE_WORKBENCH_STOCK_QUANTITY_KEYS = [
  "availableQuantity",
  "available_quantity",
  "stockQuantity",
  "stock_quantity",
  "inventoryQuantity",
  "inventory_quantity",
  "onHandQuantity",
  "on_hand_quantity",
];

function moldLabelFromText(value: string | null | undefined) {
  const text = value?.trim();
  if (!text) {
    return null;
  }
  const match = text.match(/M\d{4,}(?:[.-]?P\d+)?/i);
  return match?.[0] ?? null;
}

function firstMoldLabel(records: Array<Record<string, unknown> | null | undefined>, fallback?: string | null) {
  const direct = firstCompactText(records, PURCHASE_WORKBENCH_MOLD_KEYS);
  return direct ?? moldLabelFromText(fallback ?? "") ?? null;
}

function firstDateLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
): string | null {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const date = formatDateOnly(record[key]);
      if (date) {
        return date;
      }
    }
  }
  return null;
}

function purchaseWorkbenchDeadlineLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  details: Record<string, unknown>[],
) {
  return firstDateLabel(records, PURCHASE_WORKBENCH_DEADLINE_KEYS) ?? firstDateLabel(details, PURCHASE_WORKBENCH_DEADLINE_KEYS);
}

function uniqueCompactTexts(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
) {
  const values = new Set<string>();
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const text = compactDisplayText(record[key]);
      if (text) {
        values.add(text);
      }
    }
  }
  return Array.from(values);
}

function firstWorkbenchText(records: Array<Record<string, unknown> | null | undefined>, keys: string[]) {
  return firstCompactText(records, keys) ?? undefined;
}

function firstWorkbenchBoolean(records: Array<Record<string, unknown> | null | undefined>, keys: string[]) {
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of keys) {
      const value = getBooleanLike(record[key]);
      if (value !== null) {
        return value;
      }
    }
  }
  return null;
}

function purchaseWorkbenchSupplierNames(records: Array<Record<string, unknown> | null | undefined>) {
  const names = new Set<string>();
  const addName = (record: Record<string, unknown> | null | undefined) => {
    const label = firstCompactText(
      [record],
      [
        "supplierName",
        "supplier_name",
        "recommendedSupplierName",
        "recommended_supplier_name",
        "supplierCode",
        "supplier_code",
        "partnerName",
        "partner_name",
        "partnerCode",
        "partner_code",
      ],
    );
    if (label) {
      names.add(label);
    }
  };
  for (const record of records) {
    addName(record);
    for (const key of [
      "suppliers",
      "candidateSuppliers",
      "candidate_suppliers",
      "supplierCandidates",
      "supplier_candidates",
      "assignments",
    ]) {
      getRecordArray(record?.[key]).forEach(addName);
    }
  }
  return Array.from(names);
}

function purchaseWorkbenchRouteStatusLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  tone: PurchaseWorkbenchStatusTone,
) {
  const status = firstWorkbenchText(records, PURCHASE_WORKBENCH_ROUTE_STATUS_KEYS)?.toLowerCase();
  const priceStatus = firstWorkbenchText(records, PURCHASE_WORKBENCH_PRICE_STATUS_KEYS)?.toLowerCase();
  const shouldDispatchQuote = firstWorkbenchBoolean(records, PURCHASE_WORKBENCH_DISPATCH_QUOTE_KEYS);
  if (
    shouldDispatchQuote === false ||
    status === "direct_award" ||
    status === "priced_ready" ||
    priceStatus === "priced"
  ) {
    return "已有价，可直采";
  }
  if (
    shouldDispatchQuote === true ||
    status === "inquiry_required" ||
    status === "quote_required" ||
    priceStatus === "requires_quote"
  ) {
    return "需询价";
  }
  if (status === "preview_error") {
    return "路由预览失败";
  }
  if (tone === "pending") {
    return "确认拆单后判定";
  }
  if (tone === "active") {
    return "询价中";
  }
  if (tone === "success") {
    return "待采购决策";
  }
  if (tone === "accepting") {
    return "待供应商接单";
  }
  if (tone === "done") {
    return "跟单中";
  }
  return undefined;
}

function purchaseWorkbenchPriceStatusLabel(records: Array<Record<string, unknown> | null | undefined>) {
  const priceStatus = firstWorkbenchText(records, PURCHASE_WORKBENCH_PRICE_STATUS_KEYS)?.toLowerCase();
  if (!priceStatus) {
    return undefined;
  }
  if (["priced", "has_price", "price_ready"].includes(priceStatus)) {
    return "已有价格";
  }
  if (["requires_quote", "quote_required", "unpriced", "missing_price"].includes(priceStatus)) {
    return "需要报价";
  }
  return firstWorkbenchText(records, PURCHASE_WORKBENCH_PRICE_STATUS_KEYS);
}

function purchaseWorkbenchNextStepLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  tone: PurchaseWorkbenchStatusTone,
) {
  const routeLabel = purchaseWorkbenchRouteStatusLabel(records, tone);
  if (tone === "pending") {
    if (routeLabel === "已有价，可直采") {
      return "确认拆单后直接确认采购，并派给供应商接单";
    }
    if (routeLabel === "需询价") {
      return "确认拆单后发布询价，进入报价跟进";
    }
    return "确认拆单后提交 ERP，再按有价/无价规则进入直采或询价";
  }
  if (tone === "active") {
    return "等待供应商报价，到期或截单后提交 ERP 比价";
  }
  if (tone === "success") {
    return "报价或接单结果待采购确认，随后生成采购订单";
  }
  if (tone === "accepting") {
    return "等待供应商接单，接单后再跟进发货、到货和入库";
  }
  if (tone === "done") {
    return "关注供应商接单、发货、到货和入库";
  }
  return "等待采购流程同步下一步";
}

function preferWorkbenchOrderLabel(values: Array<string | null | undefined>) {
  const labels = values
    .map((value) => value?.trim())
    .filter((value): value is string => Boolean(value));
  if (labels.length === 0) {
    return "当前订单";
  }
  const moldPlain = labels.find((value) => /^M\d{4,}(?:[.-]?P\d+)?$/i.test(value));
  if (moldPlain) {
    return moldPlain;
  }
  const moldLike = labels.find((value) => /^M\d{4,}/i.test(value));
  if (moldLike) {
    return moldLike;
  }
  return labels.find((value) => !/^PR/i.test(value)) ?? labels[0];
}

function purchaseOrderDisplayLabel(order: ProcurementPurchaseOrder) {
  const payload = getRecord(order.payload) ?? {};
  return preferWorkbenchOrderLabel([
    firstCompactText([payload], ["requestNo", "externalOrderNo", "orderNo", "externalOrderId"]),
    order.requestNo,
    order.orderNo,
    order.externalOrderId,
    order.requestKey,
  ]);
}

function buyerTaskDisplayLabel(task: BuyerProcurementTask) {
  const erpPayload = getRecord(task.erpPayload) ?? {};
  return preferWorkbenchOrderLabel([
    task.requestNo,
    task.orderNo,
    firstCompactText([erpPayload], ["requestNo", "externalOrderNo", "orderNo", "externalOrderId"]),
    task.externalOrderId,
    task.externalRequestId,
    task.requestKey,
  ]);
}

function buyerQuoteDisplayLabel(notification: BuyerQuoteNotification) {
  const order = quoteOrderFrom(notification);
  return preferWorkbenchOrderLabel([
    notification.requestNo,
    notification.orderNo,
    order ? purchaseOrderDisplayLabel(order) : null,
  ]);
}

function normalizedWorkbenchLinkKey(value: unknown) {
  const text = compactDisplayText(value);
  return text ? text.toUpperCase() : null;
}

function addWorkbenchLinkKeys(target: Set<string>, values: unknown[]) {
  values.forEach((value) => {
    const key = normalizedWorkbenchLinkKey(value);
    if (key) {
      target.add(key);
    }
  });
}

function purchaseOrderLinkKeys(order: ProcurementPurchaseOrder | Record<string, unknown>) {
  const payload = getRecord(order.payload);
  const erpPayload = getRecord(payload?.erpPayload);
  const buyerTask = getRecord(erpPayload?.buyerTask) ?? getRecord(payload?.buyerTask);
  const keys = new Set<string>();
  addWorkbenchLinkKeys(keys, [
    order.requestKey,
    order.requestNo,
    order.orderNo,
    order.externalOrderId,
    payload?.requestKey,
    payload?.requestNo,
    payload?.orderNo,
    payload?.externalOrderNo,
    erpPayload?.requestKey,
    erpPayload?.requestNo,
    erpPayload?.orderNo,
    erpPayload?.externalOrderNo,
    buyerTask?.requestKey,
    buyerTask?.requestNo,
    buyerTask?.orderNo,
  ]);
  return keys;
}

function buyerTaskLinkKeys(task: BuyerProcurementTask) {
  const erpPayload = getRecord(task.erpPayload);
  const keys = new Set<string>();
  addWorkbenchLinkKeys(keys, [
    task.requestKey,
    task.requestNo,
    task.orderNo,
    task.externalOrderId,
    task.externalRequestId,
    erpPayload?.requestKey,
    erpPayload?.requestNo,
    erpPayload?.orderNo,
    erpPayload?.externalOrderNo,
    erpPayload?.requestId,
  ]);
  return keys;
}

function hasWorkbenchLinkMatch(left: Set<string>, right: Set<string>) {
  for (const key of left) {
    if (right.has(key)) {
      return true;
    }
  }
  return false;
}

function purchaseProjectLabel(orderLabel: string) {
  const normalized = orderLabel.trim();
  const moldMatch = normalized.match(/^(M\d{4,})(?:[.-]?P\d+)?/i);
  if (moldMatch) {
    return moldMatch[1];
  }
  const dotIndex = normalized.search(/[.-]P\d+/i);
  if (dotIndex > 0) {
    return normalized.slice(0, dotIndex);
  }
  return normalized || "当前项目";
}

const PURCHASE_WORKBENCH_MATERIAL_LABELS: Record<string, string> = {
  steel: "钢料",
  steel_plate: "钢料",
  steelplate: "钢料",
  hardware: "五金",
  hardware_standard: "五金",
  hardwarestandard: "五金",
};

function normalizeWorkbenchToken(value: string) {
  return value.trim().toLowerCase().replace(/[\s-]+/g, "_");
}

function materialGroupLabelFromText(text: string, fallback = "物料") {
  const tokenLabel = PURCHASE_WORKBENCH_MATERIAL_LABELS[normalizeWorkbenchToken(text)];
  if (tokenLabel) {
    return tokenLabel;
  }
  if (/钢|steel|plate|sheet/i.test(text)) {
    return "钢料";
  }
  if (/五金|零件|标准件|螺丝|螺钉|垫圈|轴承|hardware|standard|part|component/i.test(text)) {
    return "五金";
  }
  return fallback;
}

function materialGroupLabel(
  source: Record<string, unknown> | null | undefined,
  details: Record<string, unknown>[],
  fallback = "物料",
) {
  const sourceLabel = firstCompactText(
    [source],
    PURCHASE_WORKBENCH_MATERIAL_TYPE_KEYS,
  );
  if (sourceLabel) {
    return materialGroupLabelFromText(sourceLabel, sourceLabel);
  }
  const detailText = details
    .slice(0, 6)
    .map((detail) =>
      [
        detail.materialName,
        detail.partName,
        detail.name,
        detail.categoryName,
        detail.category_name,
        detail.category,
        detail.bizType,
        detail.biz_type,
        detail.procurementStrategy,
        detail.procurement_strategy,
        detail.materialCategory,
        detail.material_category,
        detail.sheetType,
        detail.sheet_type,
        detail.materialType,
        detail.material_type,
        detail.sourceType,
        detail.source_type,
        detail.material,
        detail.spec,
        detail.specification,
      ]
        .map(compactDisplayText)
        .filter(Boolean)
        .join(" "),
    )
    .join(" ");
  return materialGroupLabelFromText(detailText, fallback);
}

function materialGroupLabelFromRecords(
  records: Array<Record<string, unknown> | null | undefined>,
  details: Record<string, unknown>[],
  fallback = "物料",
) {
  const sourceLabel = firstCompactText(records, PURCHASE_WORKBENCH_MATERIAL_TYPE_KEYS);
  if (sourceLabel) {
    return materialGroupLabelFromText(sourceLabel, sourceLabel);
  }
  return materialGroupLabel(null, details, fallback);
}

function isMaterialTypeOnlyLabel(text: string) {
  const normalized = text.trim();
  if (!normalized) {
    return false;
  }
  if (PURCHASE_WORKBENCH_MATERIAL_LABELS[normalizeWorkbenchToken(normalized)]) {
    return true;
  }
  return ["钢料", "五金"].includes(normalized);
}

function splitTypeLabelFromText(text: string, fallback = "未匹配规则") {
  const normalized = text.trim();
  if (!normalized) {
    return fallback;
  }
  if (isMaterialTypeOnlyLabel(normalized)) {
    return fallback;
  }
  return normalized;
}

function splitTypeLabel(
  source: Record<string, unknown> | null | undefined,
  details: Record<string, unknown>[],
  fallback = "未匹配规则",
) {
  const sourceLabel = firstCompactText([source], PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS);
  if (sourceLabel) {
    return splitTypeLabelFromText(sourceLabel, fallback);
  }
  const detailLabel = firstCompactText(details, PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS);
  if (detailLabel) {
    return splitTypeLabelFromText(detailLabel, fallback);
  }
  return fallback;
}

function splitTypeLabelFromRecords(
  records: Array<Record<string, unknown> | null | undefined>,
  details: Record<string, unknown>[],
  fallback = "未同步规则类别",
) {
  const sourceLabel = firstCompactText(records, PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS);
  if (sourceLabel) {
    return splitTypeLabelFromText(sourceLabel, fallback);
  }
  const identityValues = new Set(
    records
      .flatMap((record) => PURCHASE_WORKBENCH_GROUP_IDENTITY_KEYS.map((key) => compactDisplayText(record?.[key])))
      .filter((value): value is string => Boolean(value)),
  );
  for (const record of records) {
    if (!record) {
      continue;
    }
    const groups = [
      ...getRecordArray(record.splitGroups),
      ...getRecordArray(record.groups),
      ...getRecordArray(record.dispatchGroups),
      ...getRecordArray(record.split_groups),
    ];
    const matchedGroups = groups.filter((group) =>
      PURCHASE_WORKBENCH_GROUP_IDENTITY_KEYS.some((key) => {
        const value = compactDisplayText(group[key]);
        return Boolean(value && identityValues.has(value));
      }),
    );
    const groupLabel = firstCompactText(
      matchedGroups.length > 0 ? matchedGroups : groups,
      PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS,
    );
    if (groupLabel) {
      return splitTypeLabelFromText(groupLabel, fallback);
    }
  }
  const detailLabel = firstCompactText(details, PURCHASE_WORKBENCH_SPLIT_TYPE_KEYS);
  if (detailLabel) {
    return splitTypeLabelFromText(detailLabel, fallback);
  }
  return fallback;
}

function groupTitleLabelFromRecords(
  records: Array<Record<string, unknown> | null | undefined>,
  fallback = "拆单组",
) {
  return firstCompactText(records, PURCHASE_WORKBENCH_GROUP_TITLE_KEYS) ?? fallback;
}

function groupedDetailsByMaterial(details: Record<string, unknown>[], fallbackLabel: string) {
  const groups = new Map<string, Record<string, unknown>[]>();
  for (const detail of details) {
    const label = materialGroupLabel(null, [detail], fallbackLabel);
    groups.set(label, [...(groups.get(label) ?? []), detail]);
  }
  if (groups.size === 0) {
    groups.set(fallbackLabel, []);
  }
  return Array.from(groups.entries()).map(([label, rows]) => ({ label, rows }));
}

function purchaseWorkbenchEffectiveDetails(
  group: Record<string, unknown>,
  allDetails: Record<string, unknown>[],
) {
  const groupDetails = getRecordArray(group.details);
  if (groupDetails.length > 0) {
    return dedupePurchaseWorkbenchDetails(groupDetails);
  }
  if (!Array.isArray(group.detailIndexes)) {
    return dedupePurchaseWorkbenchDetails(allDetails);
  }
  return dedupePurchaseWorkbenchDetails(group.detailIndexes
    .map((value) => {
      const index = Number(value);
      return Number.isInteger(index) && index >= 0 && index < allDetails.length ? allDetails[index] : null;
    })
    .filter((item): item is Record<string, unknown> => Boolean(item)));
}

function purchaseWorkbenchQuantityLabel(records: Array<Record<string, unknown> | null | undefined>) {
  const quantity =
    firstPositiveNumber(records, [
      "quantity",
      "qty",
      "orderQuantity",
      "order_quantity",
      "purchaseQuantity",
      "purchase_quantity",
      "requiredQuantity",
      "required_quantity",
      "demandQuantity",
      "demand_quantity",
    ]) ?? null;
  const unit = firstCompactText(records, ["unit", "unitName", "unit_name", "measureUnit", "measure_unit"]);
  if (quantity === null) {
    return unit ? `-${unit}` : "-";
  }
  return `${formatNumber(quantity)}${unit ?? ""}`;
}

function purchaseWorkbenchShortageLabel(records: Array<Record<string, unknown> | null | undefined>) {
  const direct = firstPositiveNumber(records, [
    "shortageQuantity",
    "shortage_quantity",
    "gapQuantity",
    "gap_quantity",
    "lackQuantity",
    "lack_quantity",
    "missingQuantity",
    "missing_quantity",
  ]);
  if (direct !== null) {
    return formatNumber(direct);
  }
  const required = firstPositiveNumber(records, [
    "requiredQuantity",
    "required_quantity",
    "demandQuantity",
    "demand_quantity",
    "quantity",
    "qty",
  ]);
  const available =
    firstPositiveNumber(records, PURCHASE_WORKBENCH_STOCK_QUANTITY_KEYS) ??
    firstPositiveNumber(records, PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS);
  if (required !== null && available !== null) {
    return formatNumber(Math.max(0, required - available));
  }
  return "-";
}

function purchaseWorkbenchQuantityMetricLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
  fallback: string,
) {
  const quantity = firstPositiveNumber(records, keys);
  return quantity === null ? fallback : formatNumber(quantity);
}

function hasPurchaseWorkbenchRecordArray(
  records: Array<Record<string, unknown> | null | undefined>,
  keys: string[],
) {
  return records.some((record) => record && keys.some((key) => getRecordArray(record[key]).length > 0));
}

function normalizedProcurementStatusLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  fallbackStatusLabel?: string,
) {
  const rawStatus = firstCompactText(records, PURCHASE_WORKBENCH_STATUS_KEYS);
  return rawStatus ? purchaseStatusFromRaw(rawStatus).label : fallbackStatusLabel ?? "待确认";
}

function purchaseWorkbenchDetailStatusLabel(
  detail: Record<string, unknown>,
  sourceRecords: Array<Record<string, unknown> | null | undefined>,
  fallbackStatusLabel?: string,
) {
  const explicitDetailStatus = firstCompactText([detail], PURCHASE_WORKBENCH_EXPLICIT_STATUS_KEYS);
  if (explicitDetailStatus) {
    return purchaseStatusFromRaw(explicitDetailStatus).label;
  }
  return normalizedProcurementStatusLabel(sourceRecords, fallbackStatusLabel);
}

function normalizedWarehouseStatusText(value: unknown) {
  const text = compactDisplayText(value);
  if (!text) {
    return null;
  }
  const normalized = text.toLowerCase();
  if (["completed", "complete", "done", "inbounded", "stocked", "received"].includes(normalized)) {
    return "已入库";
  }
  if (["partial", "partially_inbound", "partial_inbound", "partially_received"].includes(normalized)) {
    return "部分入库";
  }
  if (["not_shipped", "undelivered", "not_delivered"].includes(normalized) || text === "未发货") {
    return "未发货";
  }
  if (["partial_delivery", "partially_delivered", "partial_shipped"].includes(normalized) || text === "部分发货") {
    return "部分发货，待到货";
  }
  if (["delivered", "delivery_complete", "delivery_completed"].includes(normalized) || text === "已发货完成") {
    return "已发货，待到货";
  }
  if (["arrived", "arrival_confirmed", "received_pending_inbound"].includes(normalized)) {
    return "已到货，待入库";
  }
  if (["shipping", "shipped", "delivering", "delivery_created", "supplier_delivery_created"].includes(normalized)) {
    return "已发货，待到货";
  }
  if (["pending", "created", "draft", "waiting", "not_inbound", "not_received"].includes(normalized)) {
    return "未入库";
  }
  if (normalized === "1") {
    return "已入库";
  }
  if (normalized === "0") {
    return "未入库";
  }
  return text;
}

function purchaseWorkbenchWarehouseStatusLabel(
  records: Array<Record<string, unknown> | null | undefined>,
  procurementStatusLabel: string,
) {
  const required = firstPositiveNumber(records, [
    "requiredQuantity",
    "required_quantity",
    "demandQuantity",
    "demand_quantity",
    "quantity",
    "qty",
  ]);
  const inboundQuantity = firstPositiveNumber(records, PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS);
  if (inboundQuantity !== null && inboundQuantity > 0) {
    if (required !== null && inboundQuantity < required) {
      return `部分入库 ${formatNumber(inboundQuantity)}/${formatNumber(required)}`;
    }
    return `已入库 ${formatNumber(inboundQuantity)}`;
  }

  const inboundStatus = firstCompactText(records, PURCHASE_WORKBENCH_INBOUND_STATUS_KEYS);
  if (inboundStatus) {
    return normalizedWarehouseStatusText(inboundStatus) ?? inboundStatus;
  }

  const arrivalQuantity = firstPositiveNumber(records, PURCHASE_WORKBENCH_ARRIVAL_QUANTITY_KEYS);
  if (arrivalQuantity !== null && arrivalQuantity > 0) {
    return "已到货，待入库";
  }
  const arrivalStatus = firstCompactText(records, PURCHASE_WORKBENCH_ARRIVAL_STATUS_KEYS);
  if (arrivalStatus) {
    return normalizedWarehouseStatusText(arrivalStatus) ?? arrivalStatus;
  }

  const deliveryQuantity = firstPositiveNumber(records, PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS);
  if (deliveryQuantity !== null && deliveryQuantity > 0) {
    if (required !== null && deliveryQuantity < required) {
      return `部分发货 ${formatNumber(deliveryQuantity)}/${formatNumber(required)}，待到货`;
    }
    return "已发货，待到货";
  }
  const deliveryStatus = firstCompactText(records, PURCHASE_WORKBENCH_DELIVERY_STATUS_KEYS);
  if (deliveryStatus) {
    return normalizedWarehouseStatusText(deliveryStatus) ?? deliveryStatus;
  }

  const directWarehouseStatus = firstCompactText(records, PURCHASE_WORKBENCH_WAREHOUSE_STATUS_KEYS);
  if (directWarehouseStatus) {
    return normalizedWarehouseStatusText(directWarehouseStatus) ?? directWarehouseStatus;
  }

  if (hasPurchaseWorkbenchRecordArray(records, ["inbounds", "inboundRecords", "inbound_records"])) {
    return "有入库记录，待核对明细";
  }
  if (hasPurchaseWorkbenchRecordArray(records, ["arrivals", "arrivalConfirms", "arrival_confirms"])) {
    return "有到货记录，待入库";
  }
  if (
    hasPurchaseWorkbenchRecordArray(records, [
      "shipments",
      "deliveryPlans",
      "delivery_plans",
      "deliveryRecords",
      "delivery_records",
    ]) ||
    records.some((record) => getRecord(record?.lastShipment) || getRecord(record?.lastDelivery))
  ) {
    return "已发货，待到货";
  }

  if (["待拆单", "待询价", "待下单", "待接单"].includes(procurementStatusLabel)) {
    return "未进入发货";
  }
  if (procurementStatusLabel === "跟单中") {
    return "未发货（未查到发货记录）";
  }
  return "仓库未同步";
}

function purchaseWorkbenchDetailInboundComplete(detail: PurchaseWorkbenchDetail) {
  const status = detail.warehouseStatusLabel.trim();
  return (
    status === "已入库" ||
    status.startsWith("已入库 ") ||
    status === "全部入库" ||
    status.startsWith("全部入库 ")
  );
}

function purchaseWorkbenchGroupInboundComplete(group: PurchaseWorkbenchGroup) {
  return group.details.length > 0 && group.details.every(purchaseWorkbenchDetailInboundComplete);
}

function normalizePurchaseWorkbenchDetail(
  detail: Record<string, unknown>,
  index: number,
  options: {
    sourceRecords?: Array<Record<string, unknown> | null | undefined>;
    fallbackMoldNo?: string | null;
    fallbackMaterialTypeLabel?: string;
    fallbackSplitTypeLabel?: string;
    fallbackStatusLabel?: string;
  } = {},
): PurchaseWorkbenchDetail {
  const records = [detail, ...(options.sourceRecords ?? [])];
  const materialTypeLabel = materialGroupLabel(
    detail,
    [detail],
    options.fallbackMaterialTypeLabel ?? "物料",
  );
  const splitType = splitTypeLabel(detail, [], options.fallbackSplitTypeLabel ?? "未同步规则类别");
  const itemName =
    firstCompactText(records, [
      "materialName",
      "material_name",
      "partName",
      "part_name",
      "itemName",
      "item_name",
      "name",
      "material",
    ]) ?? "未命名物料";
  const partNo =
    firstCompactText(records, ["partNo", "part_no", "materialNo", "material_no", "itemNo", "item_no"]) ??
    undefined;
  const specification =
    firstCompactText(records, [
      "specification",
      "specificationText",
      "specification_text",
      "spec",
      "dimensionText",
      "dimension_text",
      "materialMark",
      "material_mark",
    ]) ?? "-";
  const sourceRecords = options.sourceRecords ?? [];
  const statusLabel = purchaseWorkbenchDetailStatusLabel(
    detail,
    sourceRecords,
    options.fallbackStatusLabel,
  );
  return {
    id:
      firstCompactText(records, ["id", "detailId", "detail_id", "requestDetailId", "request_detail_id"]) ??
      `detail-${index}`,
    moldNo: firstMoldLabel(records, options.fallbackMoldNo) ?? undefined,
    materialTypeLabel,
    splitTypeLabel: splitType,
    itemName,
    partNo,
    specification,
    quantityLabel: purchaseWorkbenchQuantityLabel(records),
    totalQuantityLabel: purchaseWorkbenchQuantityMetricLabel([detail], PURCHASE_WORKBENCH_TOTAL_QUANTITY_KEYS, "-"),
    deliveredQuantityLabel: purchaseWorkbenchQuantityMetricLabel([detail], PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS, "0"),
    inboundQuantityLabel: purchaseWorkbenchQuantityMetricLabel([detail], PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS, "0"),
    statusLabel,
    warehouseStatusLabel: purchaseWorkbenchWarehouseStatusLabel(records, statusLabel),
    shortageLabel: purchaseWorkbenchShortageLabel(records),
    receiveSiteName:
      firstCompactText(records, [
        "receiveSiteName",
        "receive_site_name",
        "receiveAddressSnapshot",
        "receive_address_snapshot",
        "warehouseName",
        "warehouse_name",
      ]) ?? undefined,
  };
}

function groupPurchaseWorkbenchDetails(
  details: Record<string, unknown>[],
  options: {
    sourceRecords?: Array<Record<string, unknown> | null | undefined>;
    fallbackProjectLabel: string;
    fallbackMaterialTypeLabel: string;
    fallbackGroupLabel?: string;
    fallbackSplitTypeLabel: string;
    fallbackStatusLabel: string;
  },
) {
  const normalized = details.map((detail, index) =>
    normalizePurchaseWorkbenchDetail(detail, index, {
      sourceRecords: options.sourceRecords,
      fallbackMoldNo: options.fallbackProjectLabel,
      fallbackMaterialTypeLabel: options.fallbackMaterialTypeLabel,
      fallbackSplitTypeLabel: options.fallbackSplitTypeLabel,
      fallbackStatusLabel: options.fallbackStatusLabel,
    }),
  );
  const groups = new Map<string, PurchaseWorkbenchDetail[]>();
  for (const detail of normalized) {
    const projectLabel = detail.moldNo ?? options.fallbackProjectLabel;
    const materialTypeLabel = detail.materialTypeLabel || options.fallbackMaterialTypeLabel;
    const split = detail.splitTypeLabel || options.fallbackSplitTypeLabel;
    const key = `${projectLabel}:${materialTypeLabel}:${split}`;
    groups.set(key, [...(groups.get(key) ?? []), detail]);
  }
  if (groups.size === 0) {
    groups.set(
      `${options.fallbackProjectLabel}:${options.fallbackMaterialTypeLabel}:${options.fallbackSplitTypeLabel}`,
      [],
    );
  }
  return Array.from(groups.entries()).map(([key, rows]) => {
    const [projectLabel, materialTypeLabel, ruleLabel] = key.split(":");
    return {
      projectLabel: projectLabel || options.fallbackProjectLabel,
      materialTypeLabel: materialTypeLabel || options.fallbackMaterialTypeLabel,
      label: options.fallbackGroupLabel || ruleLabel || options.fallbackSplitTypeLabel,
      ruleLabel: ruleLabel || options.fallbackSplitTypeLabel,
      details: rows,
    };
  });
}

function purchaseStatusFromRaw(
  status: unknown,
  options: {
    businessStage?: unknown;
    priceStatus?: unknown;
    assignmentStatuses?: string[];
  } = {},
): { label: string; tone: PurchaseWorkbenchStatusTone } {
  const normalized = compactDisplayText(status)?.toLowerCase() ?? "";
  const stage = compactDisplayText(options.businessStage)?.toLowerCase() ?? "";
  const priceStatus = compactDisplayText(options.priceStatus)?.toLowerCase() ?? "";
  const assignmentStatuses = options.assignmentStatuses ?? [];
  const hasAssignmentStatus = (targets: string[]) =>
    assignmentStatuses.some((item) => targets.includes(item.toLowerCase()));
  const pendingSplitStatuses = [
    "pending_split",
    "split_pending",
    "pending_receive_site",
    "split_grouped",
    "pending",
    "draft",
    "created",
  ];
  const acceptedStatuses = ["accepted", "order_accepted", "supplier_order_accepted", "已接单", "接单"];
  const waitingAcceptanceStatuses = [
    "awaiting_supplier_acceptance",
    "supplier_acceptance_published",
    "accept_pending",
    "pending_acceptance",
    "pending_supplier_acceptance",
    "awaiting_acceptance",
    "waiting_supplier_acceptance",
    "order_pending_acceptance",
    "已下单",
    "待接单",
    "待供应商接单",
    "待供应商确认",
    "待确认接单",
  ];
  const completedStatuses = ["closed", "completed", "done"];
  const backendDecisionStatuses = [
    "no_supplier_accepted",
    "quote_rejected_pending_backend_decision",
    "supplier_rejected_pending_backend_decision",
    "supplier_timeout_pending_backend_decision",
  ];
  const quoteCollectionStatuses = [
    "quote_collecting",
    "published",
    "awaiting_quote",
    "inquiry_sent",
    "quoted",
    "quote_collected",
    "awaiting_backend_order",
  ];
  const hasWaitingAcceptanceAssignment = hasAssignmentStatus([
    "published",
    "accept_pending",
    "awaiting_supplier_acceptance",
    "pending_acceptance",
  ]);

  if (
    acceptedStatuses.includes(normalized) ||
    completedStatuses.includes(normalized) ||
    hasAssignmentStatus(["accepted", "order_accepted", "supplier_order_accepted"])
  ) {
    return { label: "跟单中", tone: "done" };
  }
  if (
    waitingAcceptanceStatuses.includes(normalized) ||
    (stage === "purchase" &&
      (hasWaitingAcceptanceAssignment ||
        !["rejected", "order_rejected", "supplier_rejected", ...backendDecisionStatuses].includes(normalized)))
  ) {
    return { label: "待接单", tone: "accepting" };
  }
  if (
    [
      "submitted_to_erp",
      "quote_submitted_to_erp",
      "quote_rejected_pending_backend_decision",
      "supplier_rejected_pending_backend_decision",
      "supplier_timeout_pending_backend_decision",
      "no_supplier_accepted",
    ].includes(normalized) ||
    hasAssignmentStatus(["submitted_to_erp", "quote_submitted_to_erp"])
  ) {
    return { label: "待下单", tone: "success" };
  }
  if (pendingSplitStatuses.includes(normalized)) {
    return { label: "待拆单", tone: "pending" };
  }
  if (
    quoteCollectionStatuses.includes(normalized) ||
    priceStatus === "requires_quote" ||
    hasAssignmentStatus(["published"])
  ) {
    return { label: "待询价", tone: "active" };
  }
  if (!normalized) {
    return { label: "待拆单", tone: "pending" };
  }
  return { label: plainText(status, "待拆单"), tone: "muted" };
}

function purchaseProgressLabel(completedCount: number, totalCount: number) {
  return `发货进度 ${completedCount}/${totalCount}件`;
}

function purchaseWorkbenchContextLines(group: PurchaseWorkbenchGroup) {
  return [
    `订单层级：${group.projectLabel} -> ${group.orderLabel} -> ${group.label}`,
    group.rawOrderLabel !== group.orderLabel ? `订单号：${group.rawOrderLabel}` : "",
    group.queryOrderNo ? `采购订单号：${group.queryOrderNo}` : "",
    group.requestNo ? `采购申请号：${group.requestNo}` : "",
    group.requestKey ? `请求Key：${group.requestKey}` : "",
    group.externalOrderId ? `外部订单ID：${group.externalOrderId}` : "",
    group.erpOrderId ? `ERP订单ID：${group.erpOrderId}` : "",
    group.groupNo ? `ERP分组号：${group.groupNo}` : "",
    group.sourceOrderId ? `Agent订单ID：${group.sourceOrderId}` : "",
    group.moldNo ? `模号：${group.moldNo}` : "",
    `物料类别：${group.materialTypeLabel}`,
    `拆单组：${group.label}`,
    `拆单规则类别：${group.ruleLabel}`,
    group.receiveSiteName ? `收货点：${group.receiveSiteName}` : "",
    group.receiveAddressSnapshot && group.receiveAddressSnapshot !== group.receiveSiteName
      ? `收货地址：${group.receiveAddressSnapshot}`
      : "",
    group.deadlineLabel ? `订单交期：${group.deadlineLabel}` : "",
    `发货进度：${group.progressLabel}`,
    `当前状态：${group.statusLabel}`,
    group.routeStatusLabel ? `ERP流向：${group.routeStatusLabel}` : "",
    group.priceStatusLabel ? `价格状态：${group.priceStatusLabel}` : "",
    group.routeReason ? `流向依据：${group.routeReason}` : "",
    `下一步：${group.nextStepLabel}`,
    group.supplierName ? `相关供应商：${group.supplierName}` : "",
    group.candidateSupplierNames?.length
      ? `候选供应商：${group.candidateSupplierNames.join("、")}`
      : "",
    group.supplierCode ? `供应商编码：${group.supplierCode}` : "",
    group.orderSupplierIds?.length ? `供应商任务ID：${group.orderSupplierIds.join("、")}` : "",
    group.dispatchIds?.length ? `ERP派发ID：${group.dispatchIds.join("、")}` : "",
    group.taskIds?.length ? `跟单任务ID：${group.taskIds.join("、")}` : "",
    group.details.length > 0 ? `明细数量：${group.details.length}` : "",
  ].filter(Boolean);
}

function createPurchaseWorkbenchGroup(input: {
  id: string;
  projectLabel: string;
  orderLabel: string;
  rawOrderLabel?: string | null;
  label: string;
  ruleLabel?: string | null;
  moldNo?: string | null;
  materialTypeLabel?: string | null;
  queryOrderNo?: string | null;
  requestNo?: string | null;
  requestKey?: string | null;
  externalOrderId?: string | null;
  erpOrderId?: string | null;
  groupNo?: string | null;
  supplierCode?: string | null;
  receiveSiteName?: string | null;
  receiveAddressSnapshot?: string | null;
  sourceOrderId?: string | null;
  deadlineLabel?: string | null;
  orderSupplierIds?: string[];
  dispatchIds?: string[];
  taskIds?: string[];
  totalCount: number;
  completedCount?: number | null;
  statusLabel: string;
  statusTone: PurchaseWorkbenchStatusTone;
  supplierName?: string | null;
  supplierTasks?: PurchaseWorkbenchSupplierTask[];
  details?: PurchaseWorkbenchDetail[];
  sourceRecords?: Array<Record<string, unknown> | null | undefined>;
  buyerTask?: BuyerProcurementTask;
  buyerTaskGroupKey?: string | null;
  buyerTaskGroupName?: string | null;
}) {
  const totalCount = Math.max(0, Math.round(input.totalCount));
  const completedCount = Math.min(
    totalCount,
    Math.max(0, Math.round(input.completedCount ?? 0)),
  );
  const progressPercent = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
  const details = input.details ?? [];
  const sourceRecords = [
    ...(input.sourceRecords ?? []),
    ...(details as Array<Record<string, unknown>>),
  ];
  const materialTypeLabel =
    input.materialTypeLabel && input.materialTypeLabel !== "物料"
      ? input.materialTypeLabel
      : materialGroupLabelFromRecords(sourceRecords, details, input.materialTypeLabel ?? input.label);
  const candidateSupplierNames = purchaseWorkbenchSupplierNames(sourceRecords);
  const receiveSiteName =
    input.receiveSiteName ??
    firstWorkbenchText(sourceRecords, ["receiveSiteName", "receive_site_name", "warehouseName", "warehouse_name"]);
  const receiveAddressSnapshot =
    input.receiveAddressSnapshot ??
    firstWorkbenchText(sourceRecords, ["receiveAddressSnapshot", "receive_address_snapshot", "deliveryAddress", "delivery_address", "address"]);
  const routeStatusLabel = purchaseWorkbenchRouteStatusLabel(sourceRecords, input.statusTone);
  const priceStatusLabel = purchaseWorkbenchPriceStatusLabel(sourceRecords);
  const group: PurchaseWorkbenchGroup = {
    id: input.id,
    projectLabel: input.projectLabel,
    orderLabel: input.orderLabel,
    rawOrderLabel: input.rawOrderLabel ?? input.orderLabel,
    label: input.label,
    ruleLabel: input.ruleLabel ?? "未同步规则类别",
    moldNo: input.moldNo ?? undefined,
    materialTypeLabel,
    completedCount,
    queryOrderNo: input.queryOrderNo ?? undefined,
    requestNo: input.requestNo ?? undefined,
    requestKey: input.requestKey ?? undefined,
    externalOrderId: input.externalOrderId ?? undefined,
    erpOrderId: input.erpOrderId ?? undefined,
    groupNo: input.groupNo ?? undefined,
    supplierCode: input.supplierCode ?? undefined,
    receiveSiteName: receiveSiteName ?? undefined,
    receiveAddressSnapshot: receiveAddressSnapshot ?? undefined,
    sourceOrderId: input.sourceOrderId ?? undefined,
    deadlineLabel: input.deadlineLabel ?? undefined,
    orderSupplierIds: input.orderSupplierIds?.filter(Boolean),
    dispatchIds: input.dispatchIds?.filter(Boolean),
    taskIds: input.taskIds?.filter(Boolean),
    totalCount,
    progressPercent,
    progressLabel: purchaseProgressLabel(completedCount, totalCount),
    statusLabel: input.statusLabel,
    statusTone: input.statusTone,
    supplierName: input.supplierName ?? undefined,
    candidateSupplierNames,
    supplierTasks: input.supplierTasks?.filter((item) => item.supplierName),
    routeStatusLabel,
    priceStatusLabel,
    routeReason: firstWorkbenchText(sourceRecords, PURCHASE_WORKBENCH_ROUTE_REASON_KEYS),
    nextStepLabel: purchaseWorkbenchNextStepLabel(sourceRecords, input.statusTone),
    buyerTask: input.buyerTask,
    buyerTaskGroupKey: input.buyerTaskGroupKey ?? undefined,
    buyerTaskGroupName: input.buyerTaskGroupName ?? undefined,
    details,
    contextLines: [],
  };
  return { ...group, contextLines: purchaseWorkbenchContextLines(group) };
}

function purchaseWorkbenchGroupsFromOrder(order: ProcurementPurchaseOrder): PurchaseWorkbenchGroup[] {
  const payload = getRecord(order.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload);
  const sourceRecords = expandPurchaseWorkbenchRecords([order, payload, erpPayload]);
  const orderLabel = purchaseOrderDisplayLabel(order);
  const details = detailRowsFromRecord(payload);
  const fallbackProjectLabel =
    firstMoldLabel([payload, erpPayload], orderLabel) ?? purchaseProjectLabel(orderLabel);
  const assignments = Array.isArray(order.assignments) ? order.assignments : [];
  const supplierTasks = purchaseWorkbenchSupplierTasksFromOrder(order);
  const assignmentStatuses = assignments.map((assignment) => assignment.status);
  const status = purchaseStatusFromRaw(order.status, {
    businessStage: order.businessStage,
    priceStatus: order.priceStatus,
    assignmentStatuses,
  });
  const visibleSupplierTasks = purchaseWorkbenchVisibleSupplierTasks(status.tone, supplierTasks, sourceRecords);
  const supplierName =
    firstCompactText(
      visibleSupplierTasks.map((task) => ({
        supplierName: task.supplierName,
        supplierCode: task.supplierCode,
      })),
      ["supplierName", "supplierCode"],
    ) ?? undefined;
  const orderSupplierIds = visibleSupplierTasks
    .map((task) => task.id)
    .filter((id): id is string => Boolean(id) && !id.startsWith("candidate:"));
  const assignmentRecords = assignments.flatMap((assignment) =>
    expandPurchaseWorkbenchRecords([assignment, getRecord(assignment.payload), getRecord(assignment.reply)]),
  );
  const erpOrderId = firstWorkbenchText(
    sourceRecords,
    ["orderId", "order_id", "purchaseOrderId", "purchase_order_id", "sourceId", "source_id"],
  );
  const groupNo = firstWorkbenchText(
    sourceRecords,
    ["groupNo", "group_no", "splitGroupNo", "split_group_no", "erpSplitGroupNo", "erp_split_group_no"],
  );
  const supplierCode = firstWorkbenchText(assignmentRecords, ["supplierCode", "supplier_code", "partnerCode"]);
  const dispatchIds = uniqueCompactTexts(assignmentRecords, [
    "dispatchId",
    "dispatch_id",
    "erpDispatchId",
    "erp_dispatch_id",
    "supplierDispatchId",
    "supplier_dispatch_id",
  ]);
  const taskIds = uniqueCompactTexts(assignmentRecords, ["taskId", "task_id", "followupTaskId", "followup_task_id"]);
  const orderDeadlineLabel = purchaseWorkbenchDeadlineLabel(sourceRecords, details);
  const splitGroups = getRecordArray(payload.splitGroups).length
    ? getRecordArray(payload.splitGroups)
    : getRecordArray(payload.groups);
  const groups =
    splitGroups.length > 0
      ? splitGroups.flatMap((group, index) => {
          const groupDetails = purchaseWorkbenchEffectiveDetails(group, details);
          const totalCount =
            firstPositiveNumber([group], ["detailCount", "itemCount", "materialCount"]) ??
            splitGroupDetailCount(group, details) ??
            groupDetails.length;
          const fallbackMaterialTypeLabel = materialGroupLabel(
            group,
            groupDetails.length > 0 ? groupDetails : details,
            "物料",
          );
          const groupSourceRecords = expandPurchaseWorkbenchRecords([group, ...sourceRecords]);
          const fallbackSplitTypeLabel = splitTypeLabelFromRecords(
            groupSourceRecords,
            groupDetails.length > 0 ? groupDetails : details,
          );
          const groupDeadlineLabel = purchaseWorkbenchDeadlineLabel(groupSourceRecords, groupDetails) ?? orderDeadlineLabel;
          const progressTotalCount = purchaseWorkbenchProgressTotal([group], groupDetails, totalCount);
          const deliveredCount = purchaseWorkbenchDeliveredTotal([group], groupDetails);
          return groupPurchaseWorkbenchDetails(groupDetails, {
            sourceRecords: groupSourceRecords,
            fallbackProjectLabel,
            fallbackMaterialTypeLabel,
            fallbackGroupLabel: groupTitleLabelFromRecords(groupSourceRecords, splitGroupKey(group, index)),
            fallbackSplitTypeLabel,
            fallbackStatusLabel: status.label,
          }).map((detailGroup, detailGroupIndex) =>
            createPurchaseWorkbenchGroup({
              id: `order:${order.id}:${splitGroupKey(group, index)}:${detailGroup.projectLabel}:${detailGroup.materialTypeLabel}:${detailGroup.label}:${detailGroupIndex}`,
              projectLabel: detailGroup.projectLabel,
              orderLabel,
              rawOrderLabel: orderLabel,
              label: detailGroup.label,
              ruleLabel: detailGroup.ruleLabel,
              moldNo: detailGroup.projectLabel,
              materialTypeLabel: detailGroup.materialTypeLabel,
              queryOrderNo: order.orderNo,
              requestNo: order.requestNo,
              requestKey: order.requestKey,
              externalOrderId: order.externalOrderId,
              erpOrderId,
              groupNo,
              supplierCode,
              sourceOrderId: order.id,
              deadlineLabel: purchaseWorkbenchDeadlineLabel(groupSourceRecords, detailGroup.details) ?? groupDeadlineLabel,
              orderSupplierIds,
              dispatchIds,
              taskIds,
              totalCount: purchaseWorkbenchProgressTotal([group], detailGroup.details, progressTotalCount),
              completedCount: purchaseWorkbenchDeliveredTotal([group], detailGroup.details) ?? deliveredCount,
              statusLabel: status.label,
              statusTone: status.tone,
              supplierName,
              supplierTasks: visibleSupplierTasks,
              details: detailGroup.details,
              sourceRecords: groupSourceRecords,
            }),
          );
        })
      : groupPurchaseWorkbenchDetails(details, {
          sourceRecords,
          fallbackProjectLabel,
          fallbackMaterialTypeLabel: materialGroupLabelFromRecords(sourceRecords, details, "物料"),
          fallbackGroupLabel: groupTitleLabelFromRecords(sourceRecords, "拆单组"),
          fallbackSplitTypeLabel: splitTypeLabelFromRecords(sourceRecords, details),
          fallbackStatusLabel: status.label,
        }).map((group, index) => {
          const fallbackTotalCount =
            group.details.length ||
            firstPositiveNumber([payload, erpPayload], ["detailCount", "itemCount", "materialCount", "totalCount"]) ||
            0;
          return createPurchaseWorkbenchGroup({
            id: `order:${order.id}:material:${group.projectLabel}:${group.materialTypeLabel}:${group.label}:${index}`,
            projectLabel: group.projectLabel,
            orderLabel,
            rawOrderLabel: orderLabel,
            label: group.label,
            ruleLabel: group.ruleLabel,
            moldNo: group.projectLabel,
            materialTypeLabel: group.materialTypeLabel,
            queryOrderNo: order.orderNo,
            requestNo: order.requestNo,
            requestKey: order.requestKey,
            externalOrderId: order.externalOrderId,
            erpOrderId,
            groupNo,
            supplierCode,
            sourceOrderId: order.id,
            deadlineLabel: purchaseWorkbenchDeadlineLabel(sourceRecords, group.details) ?? orderDeadlineLabel,
            orderSupplierIds,
            dispatchIds,
            taskIds,
            totalCount: purchaseWorkbenchProgressTotal([payload, erpPayload], group.details, fallbackTotalCount),
            completedCount: purchaseWorkbenchDeliveredTotal([payload, erpPayload], group.details),
            statusLabel: status.label,
            statusTone: status.tone,
            supplierName,
            supplierTasks: visibleSupplierTasks,
            details: group.details,
            sourceRecords,
          });
        });
  return groups;
}

function purchaseWorkbenchGroupsFromTask(item: BuyerProcurementTaskTimelineItem): PurchaseWorkbenchGroup[] {
  const task = item.task;
  const details = taskDetails(task);
  const groups = taskSplitGroups(task);
  const orderLabel = buyerTaskDisplayLabel(task);
  const erpPayload = getRecord(task.erpPayload);
  const sourceRecords = expandPurchaseWorkbenchRecords([task, erpPayload]);
  const fallbackProjectLabel =
    firstMoldLabel([erpPayload], orderLabel) ?? purchaseProjectLabel(orderLabel);
  const status = purchaseStatusFromRaw(task.status, {
    priceStatus: task.priceStatus,
  });
  const taskDeadlineLabel = purchaseWorkbenchDeadlineLabel(sourceRecords, details);
  const taskErpOrderId = firstWorkbenchText(
    sourceRecords,
    ["orderId", "order_id", "purchaseOrderId", "purchase_order_id", "sourceId", "source_id", "requestId", "request_id"],
  );
  const taskGroupNo = firstWorkbenchText(
    sourceRecords,
    ["groupNo", "group_no", "splitGroupNo", "split_group_no", "erpSplitGroupNo", "erp_split_group_no"],
  );
  return groups.flatMap((group, index) => {
    const buyerTaskGroupKey = splitGroupKey(group, index);
    const groupDetails = purchaseWorkbenchEffectiveDetails(group, details);
    const totalCount =
      firstPositiveNumber([group], ["detailCount", "itemCount", "materialCount"]) ??
      splitGroupDetailCount(group, details) ??
      groupDetails.length;
    const groupSourceRecords = expandPurchaseWorkbenchRecords([group, ...sourceRecords]);
    const buyerTaskGroupName = groupTitleLabelFromRecords(groupSourceRecords, splitGroupName(group, index));
    const fallbackLabel = materialGroupLabelFromRecords(
      groupSourceRecords,
      groupDetails.length > 0 ? groupDetails : details,
      "物料",
    );
    const groupDeadlineLabel = purchaseWorkbenchDeadlineLabel(groupSourceRecords, groupDetails) ?? taskDeadlineLabel;
    return groupPurchaseWorkbenchDetails(groupDetails, {
      sourceRecords: groupSourceRecords,
      fallbackProjectLabel,
      fallbackMaterialTypeLabel: fallbackLabel,
      fallbackGroupLabel: groupTitleLabelFromRecords(groupSourceRecords, splitGroupKey(group, index)),
      fallbackSplitTypeLabel: splitTypeLabelFromRecords(
        groupSourceRecords,
        groupDetails.length > 0 ? groupDetails : details,
      ),
      fallbackStatusLabel: status.label,
    }).map((detailGroup, detailGroupIndex) =>
      createPurchaseWorkbenchGroup({
        id: `task:${task.id}:${splitGroupKey(group, index)}:${detailGroup.projectLabel}:${detailGroup.materialTypeLabel}:${detailGroup.label}:${detailGroupIndex}`,
        projectLabel: detailGroup.projectLabel,
        orderLabel,
        rawOrderLabel: orderLabel,
        label: detailGroup.label,
        ruleLabel: detailGroup.ruleLabel,
        moldNo: detailGroup.projectLabel,
        materialTypeLabel: detailGroup.materialTypeLabel,
        queryOrderNo: task.orderNo,
        requestNo: task.requestNo,
        requestKey: task.requestKey,
        externalOrderId: task.externalOrderId,
        erpOrderId: taskErpOrderId,
        groupNo: firstWorkbenchText(groupSourceRecords, [
          "groupNo",
          "group_no",
          "splitGroupNo",
          "split_group_no",
          "erpSplitGroupNo",
          "erp_split_group_no",
        ]) ?? taskGroupNo,
        sourceOrderId: task.id,
        deadlineLabel: purchaseWorkbenchDeadlineLabel(groupSourceRecords, detailGroup.details) ?? groupDeadlineLabel,
        totalCount: detailGroup.details.length || totalCount,
        statusLabel: status.label,
        statusTone: status.tone,
        details: detailGroup.details,
        sourceRecords: groupSourceRecords,
        buyerTask: task,
        buyerTaskGroupKey,
        buyerTaskGroupName,
      }),
    );
  });
}

function purchaseWorkbenchGroupsFromQuote(item: BuyerQuoteTimelineItem): PurchaseWorkbenchGroup[] {
  const notification = item.notification;
  const details = buyerQuoteDetails(notification);
  const order = quoteOrderFrom(notification);
  const payload = getRecord(order?.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload);
  const sourceRecords = expandPurchaseWorkbenchRecords([notification, order, payload, erpPayload]);
  const orderLabel = buyerQuoteDisplayLabel(notification);
  const fallbackProjectLabel =
    firstMoldLabel([payload, erpPayload], orderLabel) ?? purchaseProjectLabel(orderLabel);
  const status = purchaseStatusFromRaw(notification.status ?? order?.status ?? "quoted");
  const assignments = Array.isArray(order?.assignments) ? order.assignments : [];
  const supplierTasks = mergePurchaseWorkbenchSupplierTasks([
    ...(order ? purchaseWorkbenchSupplierTasksFromOrder(order) : []),
    purchaseWorkbenchSupplierTaskFromQuote(notification),
  ]);
  const orderSupplierIds = [
    notification.orderSupplierId,
    ...assignments.map((assignment) => assignment.id),
  ].filter((id): id is string => Boolean(id));
  const assignmentRecords = assignments.flatMap((assignment) =>
    expandPurchaseWorkbenchRecords([assignment, getRecord(assignment.payload), getRecord(assignment.reply)]),
  );
  const quoteSourceRecords = expandPurchaseWorkbenchRecords([
    payload,
    erpPayload,
    notification.quoteResult,
    ...assignmentRecords,
  ]);
  const erpOrderId = firstWorkbenchText(
    quoteSourceRecords,
    ["orderId", "order_id", "purchaseOrderId", "purchase_order_id", "sourceId", "source_id"],
  );
  const groupNo = firstWorkbenchText(
    quoteSourceRecords,
    ["groupNo", "group_no", "splitGroupNo", "split_group_no", "erpSplitGroupNo", "erp_split_group_no"],
  );
  const supplierCode = firstWorkbenchText(quoteSourceRecords, ["supplierCode", "supplier_code", "partnerCode"]);
  const dispatchIds = uniqueCompactTexts(quoteSourceRecords, [
    "dispatchId",
    "dispatch_id",
    "erpDispatchId",
    "erp_dispatch_id",
    "supplierDispatchId",
    "supplier_dispatch_id",
  ]);
  const taskIds = uniqueCompactTexts(quoteSourceRecords, ["taskId", "task_id", "followupTaskId", "followup_task_id"]);
  const quoteDeadlineLabel = purchaseWorkbenchDeadlineLabel(sourceRecords, details);
  return groupPurchaseWorkbenchDetails(details, {
    sourceRecords,
    fallbackProjectLabel,
    fallbackMaterialTypeLabel: materialGroupLabelFromRecords(sourceRecords, details, "物料"),
    fallbackGroupLabel: groupTitleLabelFromRecords(sourceRecords, "拆单组"),
    fallbackSplitTypeLabel: splitTypeLabelFromRecords(sourceRecords, details),
    fallbackStatusLabel: status.label,
  }).map((group, index) =>
    createPurchaseWorkbenchGroup({
      id: `quote:${notification.id}:${group.projectLabel}:${group.materialTypeLabel}:${group.label}:${index}`,
      projectLabel: group.projectLabel,
      orderLabel,
      rawOrderLabel: orderLabel,
      label: group.label,
      ruleLabel: group.ruleLabel,
      moldNo: group.projectLabel,
      materialTypeLabel: group.materialTypeLabel,
      queryOrderNo: notification.orderNo ?? order?.orderNo,
      requestNo: notification.requestNo ?? order?.requestNo,
      requestKey: order?.requestKey,
      externalOrderId: order?.externalOrderId,
      erpOrderId,
      groupNo,
      supplierCode,
      sourceOrderId: order?.id ?? notification.purchaseOrderId,
      deadlineLabel: purchaseWorkbenchDeadlineLabel(sourceRecords, group.details) ?? quoteDeadlineLabel,
      orderSupplierIds,
      dispatchIds,
      taskIds,
      totalCount: group.details.length || notification.detailCount || 0,
      statusLabel: status.label,
      statusTone: status.tone,
      supplierName: notification.supplierName ?? notification.supplierCode,
      supplierTasks,
      details: group.details,
      sourceRecords: quoteSourceRecords,
    }),
  );
}

function purchaseStatusRank(tone: PurchaseWorkbenchStatusTone) {
  return { muted: 0, pending: 1, active: 2, success: 3, accepting: 4, done: 5 }[tone];
}

function aggregatePurchaseStatus(groups: PurchaseWorkbenchGroup[]) {
  if (groups.length === 0) {
    return { label: "暂无状态", tone: "muted" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "pending")) {
    return { label: "待拆单", tone: "pending" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "active")) {
    return { label: "待询价", tone: "active" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "success")) {
    return { label: "待下单", tone: "success" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "accepting")) {
    return { label: "待接单", tone: "accepting" as PurchaseWorkbenchStatusTone };
  }
  if (groups.every((group) => group.statusTone === "done")) {
    return { label: "跟单中", tone: "done" as PurchaseWorkbenchStatusTone };
  }
  const fallback = groups.reduce(
    (best, group) => (purchaseStatusRank(group.statusTone) > purchaseStatusRank(best.statusTone) ? group : best),
    groups[0],
  );
  return { label: fallback.statusLabel, tone: fallback.statusTone };
}

function aggregatePurchaseNode(groups: PurchaseWorkbenchGroup[]) {
  const totalCount = groups.reduce((sum, group) => sum + group.totalCount, 0);
  const completedCount = groups.reduce((sum, group) => sum + group.completedCount, 0);
  const progressPercent = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
  const status = aggregatePurchaseStatus(groups);
  return {
    completedCount,
    totalCount,
    progressPercent,
    progressLabel: purchaseProgressLabel(completedCount, totalCount),
    statusLabel: status.label,
    statusTone: status.tone,
  };
}

function purchaseWorkbenchMaterialTypeTag(group: PurchaseWorkbenchGroup) {
  const label = group.materialTypeLabel;
  if (!label || label === "物料") {
    return null;
  }
  if (label.includes("钢料")) {
    return group.deadlineLabel ? `${label} · 交期 ${group.deadlineLabel}` : label;
  }
  return label;
}

function purchaseWorkbenchMaterialTypeLabels(groups: PurchaseWorkbenchGroup[]) {
  return Array.from(
    new Set(
      groups
        .map((group) => {
          const tag = purchaseWorkbenchMaterialTypeTag(group);
          if (tag) {
            return tag;
          }
          const fallbackLabel = materialGroupLabelFromRecords(
            group.details as Array<Record<string, unknown>>,
            group.details as Array<Record<string, unknown>>,
            "物料",
          );
          if (!fallbackLabel || fallbackLabel === "物料") {
            return null;
          }
          return fallbackLabel.includes("钢料") && group.deadlineLabel
            ? `${fallbackLabel} · 交期 ${group.deadlineLabel}`
            : fallbackLabel;
        })
        .filter((label): label is string => Boolean(label && label !== "物料")),
    ),
  );
}

function purchaseWorkbenchGroupMaterialScore(group: PurchaseWorkbenchGroup) {
  if (purchaseWorkbenchMaterialTypeTag(group)) {
    return 2;
  }
  const fallbackLabel = materialGroupLabelFromRecords(
    group.details as Array<Record<string, unknown>>,
    group.details as Array<Record<string, unknown>>,
    "物料",
  );
  return fallbackLabel && fallbackLabel !== "物料" ? 1 : 0;
}

function purchaseWorkbenchGroupCompletenessScore(group: PurchaseWorkbenchGroup) {
  return (
    purchaseWorkbenchGroupMaterialScore(group) * 10_000 +
    group.details.length * 100 +
    (group.supplierTasks?.length ?? 0) * 10 +
    group.contextLines.length
  );
}

function purchaseWorkbenchMaterialTypeLabelsFromOrder(order: ProcurementPurchaseOrder) {
  const payload = getRecord(order.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload);
  const details = detailRowsFromRecord(payload);
  const sourceRecords = expandPurchaseWorkbenchRecords([order, payload, erpPayload]);
  const label = materialGroupLabelFromRecords(sourceRecords, details, "物料");
  if (!label || label === "物料") {
    return [];
  }
  const deadlineLabel = purchaseWorkbenchDeadlineLabel(sourceRecords, details);
  return [label.includes("钢料") && deadlineLabel ? `${label} · 交期 ${deadlineLabel}` : label];
}

function buildPurchaseWorkbenchSnapshot(input: {
  orders: ProcurementPurchaseOrder[];
  taskItems: BuyerProcurementTaskTimelineItem[];
  quoteItems: BuyerQuoteTimelineItem[];
}): PurchaseWorkbenchSnapshot {
  const groupsByKey = new Map<string, PurchaseWorkbenchGroup>();
  const hiddenInboundKeys = new Set<string>();
  const advancedLinkKeys = new Set<string>();
  for (const order of input.orders) {
    purchaseOrderLinkKeys(order).forEach((key) => advancedLinkKeys.add(key));
  }
  for (const item of input.quoteItems) {
    const order = quoteOrderFrom(item.notification);
    addWorkbenchLinkKeys(advancedLinkKeys, [
      item.notification.requestNo,
      item.notification.orderNo,
      item.notification.purchaseOrderId,
    ]);
    if (order) {
      purchaseOrderLinkKeys(order).forEach((key) => advancedLinkKeys.add(key));
    }
  }
  const groupIdentityKey = (group: PurchaseWorkbenchGroup) =>
    [
      group.projectLabel,
      group.orderLabel,
      group.sourceOrderId ? `source:${group.sourceOrderId}` : "",
      group.orderSupplierIds?.length ? `suppliers:${group.orderSupplierIds.join(",")}` : "",
      group.label,
    ]
      .filter(Boolean)
      .join(":");
  const addGroup = (group: PurchaseWorkbenchGroup) => {
    const key = groupIdentityKey(group);
    if (hiddenInboundKeys.has(key)) {
      return;
    }
    if (purchaseWorkbenchGroupInboundComplete(group)) {
      hiddenInboundKeys.add(key);
      groupsByKey.delete(key);
      return;
    }
    const current = groupsByKey.get(key);
    if (!current) {
      groupsByKey.set(key, group);
      return;
    }
    const groupRank = purchaseStatusRank(group.statusTone);
    const currentRank = purchaseStatusRank(current.statusTone);
    if (
      groupRank > currentRank ||
      (groupRank === currentRank &&
        purchaseWorkbenchGroupCompletenessScore(group) > purchaseWorkbenchGroupCompletenessScore(current))
    ) {
      groupsByKey.set(key, group);
    }
  };
  for (const order of input.orders) {
    purchaseWorkbenchGroupsFromOrder(order).forEach(addGroup);
  }
  for (const item of input.taskItems) {
    if (hasWorkbenchLinkMatch(buyerTaskLinkKeys(item.task), advancedLinkKeys)) {
      continue;
    }
    purchaseWorkbenchGroupsFromTask(item).forEach(addGroup);
  }
  for (const item of input.quoteItems) {
    purchaseWorkbenchGroupsFromQuote(item).forEach(addGroup);
  }

  const projects = new Map<string, Map<string, PurchaseWorkbenchGroup[]>>();
  const orderMaterialLabelsByLabel = new Map<string, string[]>();
  for (const order of input.orders) {
    const labels = purchaseWorkbenchMaterialTypeLabelsFromOrder(order);
    if (labels.length > 0) {
      [
        purchaseOrderDisplayLabel(order),
        order.orderNo,
        order.requestNo,
        order.externalOrderId,
        order.requestKey,
      ]
        .map((value) => value?.trim())
        .filter((value): value is string => Boolean(value))
        .forEach((label) => orderMaterialLabelsByLabel.set(label, labels));
    }
  }
  for (const group of groupsByKey.values()) {
    const project = projects.get(group.projectLabel) ?? new Map<string, PurchaseWorkbenchGroup[]>();
    project.set(group.orderLabel, [...(project.get(group.orderLabel) ?? []), group]);
    projects.set(group.projectLabel, project);
  }

  const projectNodes = Array.from(projects.entries())
    .map(([projectLabel, orderMap]) => {
      const orders = Array.from(orderMap.entries())
        .map(([orderLabel, groups]) => {
          const materialTypeLabels = purchaseWorkbenchMaterialTypeLabels(groups);
          return {
            id: `${projectLabel}:${orderLabel}`,
            label: orderLabel,
            materialTypeLabels:
              materialTypeLabels.length > 0
                ? materialTypeLabels
                : orderMaterialLabelsByLabel.get(orderLabel.trim()) ?? [],
            groups: groups.sort((left, right) => left.label.localeCompare(right.label, "zh-CN")),
            ...aggregatePurchaseNode(groups),
          };
        })
        .sort((left, right) => left.label.localeCompare(right.label, "zh-CN"));
      const allGroups = orders.flatMap((order) => order.groups);
      return {
        id: projectLabel,
        label: projectLabel,
        orders,
        ...aggregatePurchaseNode(allGroups),
      };
    })
    .sort((left, right) => left.label.localeCompare(right.label, "zh-CN"));

  return {
    projects: projectNodes,
    followupCount: projectNodes
      .flatMap((project) => project.orders)
      .filter((order) => order.groups.length > 0).length,
    groupCount: groupsByKey.size,
  };
}

function canUsePurchaseWorkbench(
  roleKey: string,
  capability: ReturnType<typeof roleCapabilities>,
  approvalProfile: ApprovalProfile | null,
) {
  return (
    capability.buyerTasks ||
    approvalProfile === "purchase_manager" ||
    BUYER_WORKBENCH_ROLE_KEYS.has(roleKey)
  );
}

function purchaseWorkbenchActionLabel(action: PurchaseWorkbenchAction) {
  if (action === "materials") {
    return "物料分析";
  }
  if (action === "split") {
    return "拆单处理";
  }
  if (action === "inquiry") {
    return "询价跟进";
  }
  if (action === "order") {
    return "下单决策";
  }
  if (action === "acceptance") {
    return "接单跟进";
  }
  if (action === "exception") {
    return "异常上报";
  }
  return "跟单";
}

function purchaseWorkbenchDetailSnapshot(group: PurchaseWorkbenchGroup) {
  if (group.details.length === 0) {
    return "明细：工作台当前没有同步到逐项明细。";
  }
  const lines = group.details.slice(0, 18).map((detail, index) => {
    const material = [
      detail.itemName,
      detail.specification && detail.specification !== "-" ? detail.specification : "",
      [detail.partNo, detail.moldNo].filter(Boolean).join(" / "),
    ]
      .filter(Boolean)
      .join(" / ");
    return `${index + 1}. ${material || "未命名物料"} | 总数 ${detail.totalQuantityLabel} | 已发 ${detail.deliveredQuantityLabel} | 已入 ${detail.inboundQuantityLabel}`;
  });
  const more = group.details.length > lines.length ? `\n还有 ${group.details.length - lines.length} 条明细未展开。` : "";
  return `明细快照（仅工作台现有物料；列：物料 / 总数 / 已发 / 已入）：\n${lines.join("\n")}${more}`;
}

function purchaseWorkbenchQueryInstruction(group: PurchaseWorkbenchGroup) {
  if (group.queryOrderNo) {
    return `先调用 procurement_query 查询订单明细，intent=order_detail，filters.orderNo="${group.queryOrderNo}"，再和工作台快照对齐。`;
  }
  const query = group.requestNo || group.externalOrderId || group.rawOrderLabel || group.orderLabel || group.moldNo;
  return `先调用 procurement_query 按 "${query}" 查询当前采购记录，再和工作台快照对齐。`;
}

function purchaseWorkbenchFollowupQueryInstruction(group: PurchaseWorkbenchGroup) {
  if (group.queryOrderNo) {
    return `先调用 procurement_query 查询订单供应商任务，intent=order_detail，filters.orderNo="${group.queryOrderNo}"。`;
  }
  const query = group.requestNo || group.externalOrderId || group.rawOrderLabel || group.orderLabel || group.moldNo;
  return `先调用 procurement_query 按 "${query}" 查询当前采购记录和真实供应商任务ID。`;
}

function purchaseWorkbenchFollowupContext(group: PurchaseWorkbenchGroup) {
  return [
    group.progressLabel ? `当前发货/入库：${group.progressLabel}` : "",
  ].filter(Boolean).join("；");
}

function cleanWorkbenchActionPayload(payload: Record<string, unknown>) {
  return Object.fromEntries(
    Object.entries(payload).filter(([, value]) => value !== null && value !== undefined && value !== ""),
  );
}

function purchaseWorkbenchFollowupPayload(group: PurchaseWorkbenchGroup, message: string) {
  const dispatchId = group.dispatchIds?.[0];
  const taskId = group.taskIds?.[0];
  const orderSupplierId = dispatchId || taskId ? undefined : group.orderSupplierIds?.[0];
  return cleanWorkbenchActionPayload({
    eventType: "followup_inquiry_sent",
    status: "sent",
    action: "send_inquiry",
    message,
    dispatchId,
    taskId,
    orderSupplierId,
    agentOrderSupplierId: group.orderSupplierIds?.[0],
    orderNo: group.queryOrderNo ?? group.rawOrderLabel,
    requestNo: group.requestNo,
    requestKey: group.requestKey,
    externalOrderId: group.externalOrderId,
    purchaseOrderId: group.erpOrderId,
    orderId: group.erpOrderId,
    groupNo: group.groupNo,
    supplierCode: group.supplierCode,
    supplierName: group.supplierName,
    deadlineDate: group.deadlineLabel,
  });
}

function purchaseWorkbenchExceptionLaunchContent(group: PurchaseWorkbenchGroup) {
  const path = `${group.projectLabel} -> ${group.orderLabel} -> ${group.label}`;
  const context = group.contextLines.join("；");
  const snapshot = purchaseWorkbenchDetailSnapshot(group);
  const supplierTaskTarget = group.orderSupplierIds?.length
    ? `已知供应商任务ID：${group.orderSupplierIds.join("、")}。`
    : "如果后续需要落库，先用采购查询 skill 补齐真实 orderSupplierId、dispatchId 或 taskId。";
  return [
    `请准备处理采购工作台中 ${path} 的交付异常上报。`,
    "这不是默认展示表单动作，必须等采购人员在对话中明确说明异常事实、影响范围或确认要上报后，才可以调用 procurement_action.followup_status。",
    "调用异常动作时使用 eventType=followup_exception、action=report_exception，并绑定真实供应商任务 ID；缺少真实业务 ID 时不得直接落库。",
    supplierTaskTarget,
    `已知上下文：${context}。`,
    snapshot,
  ].join("\n");
}

function purchaseWorkbenchLaunchContent(group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) {
  const path = `${group.projectLabel} -> ${group.orderLabel} -> ${group.label}`;
  const context = group.contextLines.join("；");
  const snapshot = purchaseWorkbenchDetailSnapshot(group);
  const queryInstruction = purchaseWorkbenchQueryInstruction(group);
  const queryGuard =
    "请优先使用采购查询 skill 获取 ERP 当前用户范围内的真实记录；如果 ERP 二次查询暂时没有返回，也不要直接判断为没有记录，需说明工作台快照中已有记录并基于快照整理。";
  if (action === "materials") {
    return `${queryGuard}\n请分析采购工作台中 ${path} 的现有物料。${queryInstruction}输出时按“物料、总数、已发、已入”的口径说明订单内容、发货/入库差异、风险和下一步建议，不要补造工作台未出现的物料。\n已知上下文：${context}。\n${snapshot}`;
  }
  if (action === "followup") {
    const supplierTaskTarget = group.orderSupplierIds?.length
      ? `供应商任务ID：${group.orderSupplierIds.join("、")}`
      : "供应商任务ID请从查询结果中的 orderSupplierId、dispatchId 或 taskId 获取";
    const deadline = group.deadlineLabel ? `订单交期 ${group.deadlineLabel}` : "订单交期以查询结果为准";
    const message = `请确认该订单能否按${deadline}交付，并反馈当前发货、入库和异常情况。`;
    const payload = purchaseWorkbenchFollowupPayload(group, message);
    const actionLead = group.orderSupplierIds?.length
      ? "请先直接调用 procurement_action 的 followup_status"
      : `${purchaseWorkbenchFollowupQueryInstruction(group)}查到供应商任务ID后调用 procurement_action 的 followup_status`;
    const followupGuard =
      "请优先执行采购跟单 action；如果缺少真实供应商任务ID，才先用采购查询 skill 补齐 ID，不能凭空编造业务 ID。";
    const progressContext = purchaseWorkbenchFollowupContext(group);
    return `${followupGuard}\n请跟进采购工作台中 ${path}。${actionLead}，向供应商发送跟单询问：“${message}”${supplierTaskTarget}。请使用下面的采购跟单payload调用 procurement_action.followup_status。\n采购跟单payload：${JSON.stringify(payload)}\n回复采购人员时请明确说明已向供应商发送跟单询问；如果已有供应商回复，请反馈能否按时交付、当前进度、风险和建议动作。${progressContext ? `\n补充进度：${progressContext}。` : ""}`;
  }
  if (action === "exception") {
    return purchaseWorkbenchExceptionLaunchContent(group);
  }
  if (action === "split") {
    return `当前采购工作台事项仍处于待拆单阶段，请不要按供应商跟单处理。请基于工作台中 ${path} 的拆单明细，协助采购人员确认拆单分组和收货点；如需继续执行，提示采购人员在采购工作台待拆单任务中完成“确认拆单并发布询价”。\n已知上下文：${context}。\n${snapshot}`;
  }
  if (action === "inquiry") {
    return `${queryGuard}\n请跟进采购工作台中 ${path} 的询价进度。${queryInstruction}重点核对询价供应商、报价截止、已报价/未报价情况和需要催办的对象；如需要催办，请先确认真实供应商任务ID，再调用采购跟单 action。\n已知上下文：${context}。\n${snapshot}`;
  }
  if (action === "order") {
    return `${queryGuard}\n请处理采购工作台中 ${path} 的下单决策。${queryInstruction}重点核对报价结果、ERP推荐供应商、价格状态、交期和下单风险；不要越过 ERP 当前决策状态直接编造采购订单。\n已知上下文：${context}。\n${snapshot}`;
  }
  if (action === "acceptance") {
    return `${queryGuard}\n请跟进采购工作台中 ${path} 的供应商接单状态。${queryInstruction}当前事项是采购订单已生成但供应商未接单，请不要按已接单后的发货跟单处理。重点核对供应商是否已接单、是否拒单、预计交付日期和需要采购介入的风险；如果需要催办，请先确认真实供应商任务ID，再发送接单确认询问。\n已知上下文：${context}。\n${snapshot}`;
  }
  return `${queryGuard}\n请分析采购工作台中 ${path} 的现有物料。${queryInstruction}输出时按“物料、总数、已发、已入”的口径说明订单内容、发货/入库差异、风险和下一步建议。\n已知上下文：${context}。\n${snapshot}`;
}

function purchaseWorkbenchLaunchDisplayContent(group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) {
  if (action === "exception") {
    const orderNo = group.queryOrderNo ?? group.rawOrderLabel ?? group.orderLabel;
    const supplier = group.supplierName ? `，供应商：${group.supplierName}` : "";
    return `异常上报 ${orderNo}${supplier}。`;
  }
  if (action !== "followup") {
    return undefined;
  }
  const orderNo = group.queryOrderNo ?? group.rawOrderLabel ?? group.orderLabel;
  const supplier = group.supplierName ? `，供应商：${group.supplierName}` : "";
  const deadline = group.deadlineLabel ? `，交期：${group.deadlineLabel}` : "";
  return `跟单 ${orderNo}${supplier}${deadline}。`;
}

function quoteResultFrom(notification: BuyerQuoteNotification): Record<string, unknown> {
  return getRecord(notification.quoteResult) ?? {};
}

function quoteOrderFrom(notification: BuyerQuoteNotification): ProcurementPurchaseOrder | null {
  const order = getRecord(notification.order);
  if (!order || typeof order.id !== "string") {
    return null;
  }
  return order as ProcurementPurchaseOrder;
}

function buyerQuoteDetails(notification: BuyerQuoteNotification): Record<string, unknown>[] {
  const order = quoteOrderFrom(notification);
  const payload = getRecord(order?.payload) ?? {};
  const details = payload.details;
  return Array.isArray(details)
    ? details.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

function buyerQuoteLinePrices(notification: BuyerQuoteNotification): Record<string, unknown>[] {
  const quoteResult = quoteResultFrom(notification);
  return getRecordArray(quoteResult.linePrices);
}

function buyerQuoteSummary(notification: BuyerQuoteNotification) {
  const quoteResult = quoteResultFrom(notification);
  const order = quoteOrderFrom(notification);
  return {
    orderNo: notification.orderNo ?? order?.orderNo ?? "未返回单号",
    supplierName: notification.supplierName ?? "供应商",
    supplierCode: notification.supplierCode ?? "",
    detailCount: notification.detailCount ?? buyerQuoteDetails(notification).length,
    quoteCount: notification.quoteCount ?? 1,
    supplierCount: notification.supplierCount ?? 0,
    quotedAt: notification.quotedAt ?? getString(quoteResult.quotedAt),
    deliveryDate: getString(quoteResult.deliveryDate),
    deliveryDays: getNumberLike(quoteResult.deliveryDays),
    finalConfirmedPrice: quoteResult.finalConfirmedPrice,
    remark: getString(quoteResult.remark),
    status: notification.status ?? order?.status ?? "",
  };
}

function canSubmitBuyerQuote(notification: BuyerQuoteNotification) {
  const status = buyerQuoteSummary(notification).status;
  return ["quote_collecting", "awaiting_backend_order", "quote_expired"].includes(status);
}

function buyerQuoteMatchesPurchaseOrder(
  notification: BuyerQuoteNotification,
  order: ProcurementPurchaseOrder,
) {
  const payload = getRecord(order.payload) ?? {};
  const notificationKeys = [
    notification.purchaseOrderId,
    notification.orderNo,
    notification.requestNo,
  ].map(normalizedWorkbenchLinkKey).filter((item): item is string => Boolean(item));
  if (!notificationKeys.length) {
    return false;
  }
  const orderKeys = [
    order.id,
    order.orderNo,
    order.requestNo,
    order.externalOrderId,
    payload.orderNo,
    payload.requestNo,
    payload.externalOrderNo,
    payload.externalOrderId,
  ].map(normalizedWorkbenchLinkKey).filter((item): item is string => Boolean(item));
  return notificationKeys.some((key) => orderKeys.includes(key));
}

function canSubmitBuyerQuoteForCurrentOrders(
  notification: BuyerQuoteNotification,
  orders: ProcurementPurchaseOrder[],
) {
  const currentOrder = orders.find((order) => buyerQuoteMatchesPurchaseOrder(notification, order));
  if (!currentOrder) {
    return canSubmitBuyerQuote(notification);
  }
  const payload = getRecord(currentOrder.payload) ?? {};
  const businessStage = compactDisplayText(currentOrder.businessStage ?? payload.businessStage)?.toLowerCase();
  if (businessStage && businessStage !== "quote") {
    return false;
  }
  return canSubmitBuyerQuote({
    ...notification,
    status: currentOrder.status,
    order: currentOrder,
  });
}

function purchaseWorkbenchSupplierStatusLabel(status: string | null | undefined) {
  const normalized = String(status || "").toLowerCase();
  if (["queued_acceptance", "acceptance_queued", "queued"].includes(normalized)) {
    return "排队待派";
  }
  if (["quoted", "quote_submitted", "quote_received"].includes(normalized)) {
    return "已报价";
  }
  if (["submitted_to_erp", "quote_submitted_to_erp"].includes(normalized)) {
    return "已提交ERP";
  }
  if (["accepted", "order_accepted", "supplier_order_accepted"].includes(normalized)) {
    return "已接单";
  }
  if (["rejected", "order_rejected", "supplier_rejected"].includes(normalized)) {
    return "已拒绝";
  }
  if (["expired", "quote_expired"].includes(normalized)) {
    return "已过期";
  }
  if (["closed", "not_awarded_by_erp"].includes(normalized)) {
    return "未中标";
  }
  if (["awaiting_supplier_acceptance", "accept_pending", "published"].includes(normalized)) {
    return "待回复";
  }
  return plainText(status, "待报价");
}

function purchaseWorkbenchSupplierTaskHasQuote(task: PurchaseWorkbenchSupplierTask) {
  return (
    task.statusLabel === "已报价" ||
    task.statusLabel === "已提交ERP" ||
    getNumberLike(task.finalConfirmedPrice) !== null ||
    Boolean(task.quoteNotification)
  );
}

function purchaseWorkbenchSupplierTaskIsAccepted(task: PurchaseWorkbenchSupplierTask) {
  return ["accepted", "order_accepted", "supplier_order_accepted"].includes(task.status.toLowerCase());
}

function purchaseWorkbenchSupplierTaskIsRejectedOrClosed(task: PurchaseWorkbenchSupplierTask) {
  return [
    "closed",
    "not_awarded_by_erp",
    "rejected",
    "order_rejected",
    "supplier_rejected",
    "expired",
    "quote_expired",
  ].includes(task.status.toLowerCase());
}

function purchaseWorkbenchSupplierTaskIsAcceptanceCandidate(task: PurchaseWorkbenchSupplierTask) {
  if (purchaseWorkbenchSupplierTaskIsRejectedOrClosed(task)) {
    return false;
  }
  return [
    "accepted",
    "order_accepted",
    "supplier_order_accepted",
    "awaiting_supplier_acceptance",
    "accept_pending",
    "pending_acceptance",
    "published",
    "queued_acceptance",
    "acceptance_queued",
    "queued",
  ].includes(task.status.toLowerCase());
}

function purchaseWorkbenchSupplierTaskAliases(task: PurchaseWorkbenchSupplierTask) {
  return [task.supplierId, task.supplierCode, task.supplierName, task.id].filter(
    (item): item is string => Boolean(item),
  );
}

function purchaseWorkbenchCandidateSupplierTasks(
  records: Array<Record<string, unknown> | null | undefined>,
) {
  const suppliers: PurchaseWorkbenchSupplierTask[] = [];
  const seen = new Set<string>();
  const addSupplier = (record: Record<string, unknown>, index: number) => {
    const supplierId = firstCompactText(
      [record],
      ["supplierId", "supplier_id", "externalSupplierId", "external_supplier_id", "partnerId", "partner_id"],
    );
    const supplierCode = firstCompactText([record], ["supplierCode", "supplier_code", "partnerCode", "partner_code"]);
    const supplierName = firstCompactText([record], ["supplierName", "supplier_name", "partnerName", "partner_name"]);
    const key = supplierId ?? supplierCode ?? supplierName;
    if (!key || seen.has(key)) {
      return;
    }
    seen.add(key);
    suppliers.push({
      id: `candidate:${key}`,
      supplierId: supplierId ?? undefined,
      supplierCode: supplierCode ?? undefined,
      supplierName: supplierName ?? supplierCode ?? "供应商",
      priorityIndex: getNumberLike(record.priorityIndex ?? record.priority_index ?? record.rankNo ?? record.rank_no) ?? index + 1,
      status: "queued_acceptance",
      statusLabel: "排队待派",
      quoteNotification: null,
    });
  };
  for (const record of records) {
    if (!record) {
      continue;
    }
    for (const key of ["candidateSuppliers", "candidate_suppliers", "supplierCandidates", "supplier_candidates"]) {
      getRecordArray(record[key]).forEach(addSupplier);
    }
  }
  return suppliers;
}

function purchaseWorkbenchAcceptanceQueueTasks(
  tasks: PurchaseWorkbenchSupplierTask[],
  records: Array<Record<string, unknown> | null | undefined>,
) {
  const candidates = purchaseWorkbenchCandidateSupplierTasks(records);
  if (candidates.length === 0) {
    return tasks.filter(
      (task) => purchaseWorkbenchSupplierTaskIsAcceptanceCandidate(task) || task.statusLabel === "已拒绝",
    );
  }
  const taskByAlias = new Map<string, PurchaseWorkbenchSupplierTask>();
  for (const task of tasks) {
    purchaseWorkbenchSupplierTaskAliases(task).forEach((alias) => taskByAlias.set(alias, task));
  }
  const usedTaskIds = new Set<string>();
  const queued = candidates.map((candidate) => {
    const matched = purchaseWorkbenchSupplierTaskAliases(candidate)
      .map((alias) => taskByAlias.get(alias))
      .find((task): task is PurchaseWorkbenchSupplierTask => Boolean(task));
    if (!matched) {
      return candidate;
    }
    usedTaskIds.add(matched.id);
    return {
      ...candidate,
      ...matched,
      priorityIndex: matched.priorityIndex ?? candidate.priorityIndex,
      quoteNotification: matched.quoteNotification ?? null,
    };
  });
  const extraTasks = tasks.filter(
    (task) =>
      !usedTaskIds.has(task.id) &&
      (purchaseWorkbenchSupplierTaskIsAcceptanceCandidate(task) || task.statusLabel === "已拒绝"),
  );
  return [...queued, ...extraTasks];
}

function purchaseWorkbenchVisibleSupplierTasks(
  tone: PurchaseWorkbenchStatusTone,
  tasks: PurchaseWorkbenchSupplierTask[],
  records: Array<Record<string, unknown> | null | undefined> = [],
) {
  if (tone === "success") {
    return tasks.filter(purchaseWorkbenchSupplierTaskHasQuote);
  }
  if (tone === "accepting") {
    return purchaseWorkbenchAcceptanceQueueTasks(tasks, records);
  }
  if (tone === "done") {
    return tasks.filter(purchaseWorkbenchSupplierTaskIsAccepted);
  }
  return tasks;
}

function quoteNotificationFromAssignment(
  order: ProcurementPurchaseOrder,
  assignment: ProcurementOrderAssignment,
): BuyerQuoteNotification | null {
  const reply = getRecord(assignment.reply);
  const linePrices = getRecordArray(reply?.linePrices);
  const hasQuote =
    assignment.status === "quoted" ||
    getNumberLike(reply?.finalConfirmedPrice) !== null ||
    linePrices.length > 0;
  if (!reply || !hasQuote) {
    return null;
  }
  const orderPayload = getRecord(order.payload) ?? {};
  const detailCount = getRecordArray(orderPayload.details).length;
  const assignments = Array.isArray(order.assignments) ? order.assignments : [];
  const quoteCount = assignments.filter((item) => item.status === "quoted" || Boolean(item.reply)).length;
  return {
    id: `assignment:${assignment.id}`,
    purchaseOrderId: assignment.purchaseOrderId || order.id,
    orderSupplierId: assignment.id,
    orderNo: order.orderNo,
    requestNo: order.requestNo,
    status: order.status,
    supplierCode: assignment.supplierCode,
    supplierName: assignment.supplierName,
    detailCount,
    supplierCount: assignments.length,
    quoteCount,
    quotedAt: assignment.repliedAt ?? getString(reply.quotedAt),
    quoteExpiresAt: order.quoteExpiresAt ?? assignment.deadlineAt,
    quoteResult: reply,
    order,
  };
}

function purchaseWorkbenchSupplierTaskFromAssignment(
  order: ProcurementPurchaseOrder,
  assignment: ProcurementOrderAssignment,
): PurchaseWorkbenchSupplierTask {
  const reply = getRecord(assignment.reply);
  const payload = getRecord(assignment.payload) ?? {};
  const quoteNotification = quoteNotificationFromAssignment(order, assignment);
  const finalConfirmedPrice = reply?.finalConfirmedPrice ?? payload.finalConfirmedPrice;
  return {
    id: assignment.id,
    supplierId: assignment.supplierId,
    supplierCode: assignment.supplierCode,
    supplierName: plainText(assignment.supplierName ?? assignment.supplierCode, "供应商"),
    priorityIndex: assignment.priorityIndex,
    status: assignment.status,
    statusLabel: purchaseWorkbenchSupplierStatusLabel(assignment.status),
    finalConfirmedPrice:
      typeof finalConfirmedPrice === "number" || typeof finalConfirmedPrice === "string"
        ? finalConfirmedPrice
        : null,
    deliveryDate: getString(reply?.deliveryDate ?? payload.deliveryDate),
    deliveryDays: getNumberLike(reply?.deliveryDays ?? payload.deliveryDays),
    quotedAt: assignment.repliedAt ?? getString(reply?.quotedAt),
    deadlineAt: assignment.deadlineAt,
    submittedAt: assignment.submittedAt,
    closedAt: assignment.closedAt,
    quoteNotification,
  };
}

function purchaseWorkbenchSupplierTaskFromQuote(notification: BuyerQuoteNotification): PurchaseWorkbenchSupplierTask {
  const quoteResult = quoteResultFrom(notification);
  const finalConfirmedPrice = quoteResult.finalConfirmedPrice;
  return {
    id: notification.orderSupplierId,
    supplierCode: notification.supplierCode ?? undefined,
    supplierName: plainText(notification.supplierName ?? notification.supplierCode, "供应商"),
    status: notification.status ?? "quoted",
    statusLabel: "已报价",
    finalConfirmedPrice:
      typeof finalConfirmedPrice === "number" || typeof finalConfirmedPrice === "string"
        ? finalConfirmedPrice
        : null,
    deliveryDate: getString(quoteResult.deliveryDate),
    deliveryDays: getNumberLike(quoteResult.deliveryDays),
    quotedAt: notification.quotedAt ?? getString(quoteResult.quotedAt),
    deadlineAt: notification.quoteExpiresAt,
    quoteNotification: notification,
  };
}

function purchaseWorkbenchSupplierTasksFromOrder(order: ProcurementPurchaseOrder) {
  const assignments = Array.isArray(order.assignments) ? order.assignments : [];
  return assignments.map((assignment) => purchaseWorkbenchSupplierTaskFromAssignment(order, assignment));
}

function mergePurchaseWorkbenchSupplierTasks(
  tasks: PurchaseWorkbenchSupplierTask[],
): PurchaseWorkbenchSupplierTask[] {
  const byId = new Map<string, PurchaseWorkbenchSupplierTask>();
  const aliasToKey = new Map<string, string>();
  for (const task of tasks) {
    const aliases = [task.supplierId, task.supplierCode, task.supplierName, task.id].filter(
      (item): item is string => Boolean(item),
    );
    const matchedKey = aliases.map((alias) => aliasToKey.get(alias)).find((alias): alias is string => Boolean(alias));
    const key = matchedKey ?? aliases[0];
    const existing = byId.get(key);
    byId.set(key, {
      ...(existing ?? {}),
      ...task,
      quoteNotification: task.quoteNotification ?? existing?.quoteNotification ?? null,
    });
    for (const alias of aliases) {
      aliasToKey.set(alias, key);
    }
  }
  return Array.from(byId.values());
}

function routePreviewLabel(route: BuyerTaskRoutePreview) {
  return plainText(route.groupNo ?? route.groupId, "当前分组");
}

function pricedRoutePreviewSummary(route: BuyerTaskRoutePreview) {
  const supplier = plainText(route.recommendedSupplierName, "推荐供应商");
  const price = formatNumber(route.finalConfirmedPrice ?? route.suggestedPrice);
  return `${routePreviewLabel(route)} ${supplier} ${price}`;
}

function awardResultSummary(award: BuyerTaskAwardResult) {
  const group = plainText(award.groupNo ?? award.groupId, "当前分组");
  const supplier = plainText(award.supplierName, "供应商");
  const price = formatNumber(award.finalConfirmedPrice);
  const orderNo = plainText(award.order?.orderNo, "");
  return [group, supplier, price, orderNo ? `订单 ${orderNo}` : ""].filter(Boolean).join(" ");
}

function routeActionLabel(action: BuyerTaskRouteAction) {
  return plainText(action.groupNo ?? action.groupId, "当前分组");
}

function routeActionSummary(action: BuyerTaskRouteAction) {
  return [routeActionLabel(action), plainText(action.message, "")].filter(Boolean).join(" ");
}

function isQuotePublishOrder(order: ProcurementPurchaseOrder) {
  return order.businessStage !== "purchase" && order.payload?.requiresPrice !== false;
}

function buyerTaskPublishMessage(task: BuyerProcurementTask, result: PublishBuyerInquiryResult) {
  const routePreviews = Array.isArray(result.routePreviews) ? result.routePreviews : [];
  const routeActions = Array.isArray(result.routeActions) ? result.routeActions : [];
  const awards = Array.isArray(result.awards) ? result.awards : [];
  const orderNos = result.orders
    .filter(isQuotePublishOrder)
    .map((order) => order.orderNo)
    .filter((value): value is string => typeof value === "string" && value.trim().length > 0);
  const pricedRoutes = routePreviews.filter(
    (route) => route.priceStatus === "priced" && route.shouldDispatchQuote === false,
  );
  const quoteRoutes = routePreviews.filter((route) => route.shouldDispatchQuote === true);
  const manualRoutes = routePreviews.filter(
    (route) => route.routeStatus === "manual_review" && route.shouldDispatchQuote === false,
  );
  const blockedRoutes = routePreviews.filter((route) => route.routeStatus === "blocked");
  const previewErrors = routePreviews.filter((route) => route.routeStatus === "preview_error");
  const routedQuoteActions = routeActions.filter(
    (action) => action.action === "dispatch_quote" && action.status === "routed",
  );
  const routedDirectActions = routeActions.filter(
    (action) => action.action === "direct_award" && action.status === "routed",
  );
  const manualRouteActions = routeActions.filter(
    (action) => action.action === "manual_review" && action.status !== "routed",
  );
  const blockedRouteActions = routeActions.filter(
    (action) => action.action === "blocked" || action.status === "blocked",
  );
  const failedRouteActions = routeActions.filter(
    (action) => action.status === "failed" || action.status === "failed_no_erp_suppliers",
  );
  const messages: string[] = [];

  if (routeActions.length > 0) {
    if (routedDirectActions.length > 0) {
      messages.push(
        `ERP 已生成采购订单并派发供应商接单：${routedDirectActions.map(routeActionLabel).join("、")}`,
      );
    }
    if (routedQuoteActions.length > 0) {
      messages.push(
        `ERP 已发布询价，供应商报价待办已生成：${routedQuoteActions.map(routeActionLabel).join("、")}`,
      );
    }
    if (manualRouteActions.length > 0) {
      messages.push(`ERP 要求人工复核：${manualRouteActions.map(routeActionSummary).join("、")}`);
    }
    if (blockedRouteActions.length > 0) {
      messages.push(`ERP 已阻断部分分组：${blockedRouteActions.map(routeActionSummary).join("、")}`);
    }
    if (failedRouteActions.length > 0) {
      messages.push(`部分分组执行失败：${failedRouteActions.map(routeActionSummary).join("、")}`);
    }
  } else if (awards.length > 0) {
    messages.push(
      `ERP 已识别已有价格，已自动确认供应商并推送接单：${awards.map(awardResultSummary).join("、")}`,
    );
  } else if (pricedRoutes.length > 0) {
    messages.push(
      `ERP 已识别已有价格，等待确认供应商/下单：${pricedRoutes.map(pricedRoutePreviewSummary).join("、")}`,
    );
  }
  if (routeActions.length === 0 && orderNos.length > 0) {
    const prefix = quoteRoutes.length > 0 ? "ERP 判断需询价" : "已提交拆单";
    messages.push(`${prefix}，已开始自动询价：${orderNos.join("、")}`);
  }
  if (routeActions.length === 0 && manualRoutes.length > 0) {
    messages.push(
      `ERP 要求人工复核：${manualRoutes
        .map((route) => `${routePreviewLabel(route)} ${route.routeReason ?? ""}`.trim())
        .join("、")}`,
    );
  }
  if (routeActions.length === 0 && blockedRoutes.length > 0) {
    messages.push(
      `ERP 已阻断部分分组：${blockedRoutes
        .map((route) => `${routePreviewLabel(route)} ${route.routeReason ?? ""}`.trim())
        .join("、")}`,
    );
  }
  if (routeActions.length === 0 && previewErrors.length > 0) {
    messages.push(
      `部分分组路由预览失败，已按询价兜底处理：${previewErrors.map(routePreviewLabel).join("、")}`,
    );
  }
  if (messages.length > 0) {
    return `${messages.join("；")}。`;
  }
  return `已提交拆单：${task.orderNo ?? task.requestNo ?? "当前采购任务"}。`;
}

function buyerTaskPublishStep(result: PublishBuyerInquiryResult) {
  const routePreviews = Array.isArray(result.routePreviews) ? result.routePreviews : [];
  const routeActions = Array.isArray(result.routeActions) ? result.routeActions : [];
  const awards = Array.isArray(result.awards) ? result.awards : [];
  const quoteRoutes = routePreviews.filter((route) => route.shouldDispatchQuote === true);
  const pricedRoutes = routePreviews.filter(
    (route) => route.priceStatus === "priced" && route.shouldDispatchQuote === false,
  );
  const manualRoutes = routePreviews.filter(
    (route) => route.routeStatus === "manual_review" && route.shouldDispatchQuote === false,
  );
  const blockedRoutes = routePreviews.filter((route) => route.routeStatus === "blocked");
  const previewErrors = routePreviews.filter((route) => route.routeStatus === "preview_error");
  const routedQuoteActions = routeActions.filter(
    (action) => action.action === "dispatch_quote" && action.status === "routed",
  );
  const routedDirectActions = routeActions.filter(
    (action) => action.action === "direct_award" && action.status === "routed",
  );
  const blockedRouteActions = routeActions.filter(
    (action) =>
      action.status === "blocked" ||
      action.status === "failed" ||
      action.status === "failed_no_erp_suppliers" ||
      action.action === "manual_review",
  );
  const quoteOrders = result.orders.filter(isQuotePublishOrder);
  const purchaseOrders = result.orders.filter((order) => order.businessStage === "purchase");
  const steps: string[] = [];

  if (routedQuoteActions.length > 0 || quoteRoutes.length > 0 || quoteOrders.length > 0 || previewErrors.length > 0) {
    steps.push("自动询价/供应商报价");
  }
  if (routedDirectActions.length > 0 || awards.length > 0 || purchaseOrders.length > 0) {
    steps.push("自动派单/供应商接单");
  }
  if (manualRoutes.length > 0 || pricedRoutes.length > 0) {
    steps.push("人工复核/确认供应商");
  }
  if (blockedRouteActions.length > 0 || blockedRoutes.length > 0) {
    steps.push("异常处理");
  }
  if (steps.length === 0 && result.task.status === "route_resolved") {
    steps.push("路由完成，等待后续处理");
  }

  return `当前进入步骤：${steps.length > 0 ? steps.join("、") : "采购决策/待办刷新"}`;
}

function buyerProcurementTaskLabel(task: BuyerProcurementTask) {
  return plainText(task.requestNo ?? task.orderNo ?? task.externalRequestId ?? task.requestKey, "");
}

function isVisibleBuyerProcurementTask(task: BuyerProcurementTask) {
  const label = buyerProcurementTaskLabel(task);
  return task.status === "pending_split" && label.length > 0;
}

function shouldRefreshBuyerTaskSplitDetail(task: BuyerProcurementTask) {
  const groups = Array.isArray(task.splitGroups) ? task.splitGroups : [];
  const erpPayload = getRecord(task.erpPayload);
  const requestId = plainText(
    task.externalRequestId ?? erpPayload?.externalRequestId ?? erpPayload?.requestId,
    "",
  );
  return task.status === "pending_split" && groups.length <= 1 && /^\d+$/.test(requestId);
}

function purchaseWorkbenchGroupSupplierLabel(group: PurchaseWorkbenchGroup) {
  const taskNames = purchaseWorkbenchVisibleSupplierTasks(group.statusTone, group.supplierTasks ?? [])
    .map((task) => task.supplierName)
    .filter(Boolean);
  const names = taskNames.length
    ? taskNames
    : ["pending", "active"].includes(group.statusTone) && group.candidateSupplierNames?.length
    ? group.candidateSupplierNames
    : group.supplierName
      ? [group.supplierName]
      : [];
  if (names.length === 0) {
    return group.statusTone === "pending" ? "确认拆单后匹配" : "-";
  }
  const visible = names.slice(0, 3).join("、");
  return names.length > 3 ? `${visible} 等 ${names.length} 家` : visible;
}

function purchaseWorkbenchGroupReceiveLabel(group: PurchaseWorkbenchGroup) {
  return group.receiveSiteName ?? group.receiveAddressSnapshot ?? "待确认";
}

function purchaseWorkbenchGroupFocusTitle(group: PurchaseWorkbenchGroup) {
  if (group.statusTone === "pending") {
    return "拆单关注";
  }
  if (group.statusTone === "active") {
    return "询价关注";
  }
  if (group.statusTone === "success") {
    return "下单关注";
  }
  if (group.statusTone === "accepting") {
    return "接单关注";
  }
  if (group.statusTone === "done") {
    return "跟单关注";
  }
  return "当前关注";
}

function purchaseWorkbenchGroupFocusItems(group: PurchaseWorkbenchGroup) {
  const supplierLabel = purchaseWorkbenchGroupSupplierLabel(group);
  if (group.statusTone === "pending") {
    return [
      { label: "拆单依据", value: group.ruleLabel },
      { label: "收货点", value: purchaseWorkbenchGroupReceiveLabel(group) },
      { label: "候选供应商", value: supplierLabel },
      { label: "后续流向", value: group.routeStatusLabel ?? "确认后判定" },
    ];
  }
  if (group.statusTone === "active") {
    return [
      { label: "询价对象", value: supplierLabel },
      { label: "报价截止", value: group.deadlineLabel ?? "-" },
      { label: "价格状态", value: group.priceStatusLabel ?? "等待报价" },
      { label: "后续流向", value: group.nextStepLabel },
    ];
  }
  if (group.statusTone === "success") {
    return [
      { label: "当前供应商", value: supplierLabel },
      { label: "价格状态", value: group.priceStatusLabel ?? "报价已回收" },
      { label: "ERP流向", value: group.routeStatusLabel ?? "待采购决策" },
      { label: "后续流向", value: group.nextStepLabel },
    ];
  }
  if (group.statusTone === "accepting") {
    return [
      { label: "当前供应商", value: supplierLabel },
      { label: "接单状态", value: group.statusLabel },
      { label: "ERP派发ID", value: group.dispatchIds?.join("、") || "-" },
      { label: "后续流向", value: group.nextStepLabel },
    ];
  }
  return [
    { label: "当前供应商", value: supplierLabel },
    { label: "ERP派发ID", value: group.dispatchIds?.join("、") || "-" },
    { label: "发货进度", value: group.progressLabel },
    { label: "入库状态", value: group.details[0]?.warehouseStatusLabel ?? "待同步" },
  ];
}

function purchaseWorkbenchTaskComponents(group: PurchaseWorkbenchGroup): PurchaseWorkbenchTaskComponent[] {
  const supplierLabel = purchaseWorkbenchGroupSupplierLabel(group);
  const receiveLabel = purchaseWorkbenchGroupReceiveLabel(group);
  if (group.statusTone === "pending") {
    return [
      {
        kind: "split",
        title: "拆单",
        statusLabel: group.statusLabel,
        summary: "确认拆单分组、收货点和候选供应商，完成后由系统按 ERP 规则进入询价或直采。",
        actionLabel: "创建拆单会话",
        action: "split",
        meta: [
          { label: "拆单组", value: group.label },
          { label: "收货点", value: receiveLabel },
          { label: "候选供应商", value: supplierLabel },
          { label: "后续流向", value: group.routeStatusLabel ?? "确认后判定" },
        ],
      },
    ];
  }
  if (group.statusTone === "active") {
    return [
      {
        kind: "inquiry",
        title: "询价跟进",
        statusLabel: group.statusLabel,
        summary: "跟进供应商报价、报价截止和未回报价对象，必要时创建会话催办或核对报价。",
        actionLabel: "创建询价会话",
        action: "inquiry",
        meta: [
          { label: "询价对象", value: supplierLabel },
          { label: "报价截止", value: group.deadlineLabel ?? "-" },
          { label: "价格状态", value: group.priceStatusLabel ?? "等待报价" },
          { label: "供应商任务", value: group.orderSupplierIds?.length ? `${group.orderSupplierIds.length} 个` : "-" },
        ],
      },
    ];
  }
  if (group.statusTone === "success") {
    return [
      {
        kind: "order",
        title: "下单决策",
        statusLabel: group.statusLabel,
        summary: "核对报价、ERP推荐供应商和交期风险，确认后进入采购订单和供应商接单。",
        actionLabel: "创建下单会话",
        action: "order",
        meta: [
          { label: "供应商", value: supplierLabel },
          { label: "价格状态", value: group.priceStatusLabel ?? "报价已回收" },
          { label: "ERP流向", value: group.routeStatusLabel ?? "待采购决策" },
          { label: "决策依据", value: group.routeReason ?? group.nextStepLabel },
        ],
      },
    ];
  }
  if (group.statusTone === "accepting") {
    return [
      {
        kind: "acceptance",
        title: "接单",
        statusLabel: group.statusLabel,
        summary: "采购订单已生成，等待供应商接单或反馈拒单，接单后才进入发货跟单。",
        actionLabel: "创建接单会话",
        action: "acceptance",
        meta: [
          { label: "供应商", value: supplierLabel },
          { label: "接单状态", value: group.statusLabel },
          { label: "ERP派发ID", value: group.dispatchIds?.join("、") || "-" },
          { label: "后续流向", value: group.nextStepLabel },
        ],
      },
    ];
  }
  if (group.statusTone === "done") {
    return [
      {
        kind: "followup",
        title: "跟单",
        statusLabel: group.statusLabel,
        summary: "跟进供应商接单、发货、到货和入库，必要时创建会话向供应商催办。",
        actionLabel: "创建跟单会话",
        action: "followup",
        meta: [
          { label: "供应商", value: supplierLabel },
          { label: "ERP派发ID", value: group.dispatchIds?.join("、") || "-" },
          { label: "发货进度", value: group.progressLabel },
          { label: "入库状态", value: group.details[0]?.warehouseStatusLabel ?? "待同步" },
        ],
      },
    ];
  }
  return [
    {
      kind: "inquiry",
      title: "采购事项",
      statusLabel: group.statusLabel,
      summary: "当前事项状态未完整同步，可创建会话查询 ERP 最新状态。",
      actionLabel: "创建会话",
      action: "materials",
      meta: [
        { label: "订单", value: group.orderLabel },
        { label: "物料组", value: group.label },
        { label: "状态", value: group.statusLabel },
        { label: "下一步", value: group.nextStepLabel },
      ],
    },
  ];
}

function purchaseWorkbenchPrimaryAction(group: PurchaseWorkbenchGroup): PurchaseWorkbenchAction {
  if (group.statusTone === "pending") {
    return "split";
  }
  if (group.statusTone === "active") {
    return "inquiry";
  }
  if (group.statusTone === "success") {
    return "order";
  }
  if (group.statusTone === "accepting") {
    return "acceptance";
  }
  if (group.statusTone === "done") {
    return "followup";
  }
  return "materials";
}

function PurchaseWorkbenchSplitTaskCard({
  busy,
  group,
  relatedGroups,
  receiveSites,
  onPublish,
}: {
  busy: boolean;
  group: PurchaseWorkbenchGroup;
  relatedGroups: PurchaseWorkbenchGroup[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  onPublish: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
}) {
  const task = group.buyerTask;
  const rawDetails = task ? taskDetails(task) : [];
  const rawGroups = task ? taskSplitGroups(task) : [];
  const displayGroups = relatedGroups.length > 0 ? relatedGroups : [group];
  const displayGroupKey = displayGroups.map((item) => `${item.id}:${item.details.length}`).join("|");
  const displayDetailCount = displayGroups.reduce((sum, item) => sum + item.details.length, 0);
  const receiveSiteOptions = receiveSites.length > 0 ? receiveSites : BUYER_RECEIVE_SITE_FALLBACKS;
  const groupSelectionKey = rawGroups
    .map((item, index) => `${splitGroupKey(item, index)}:${plainText(item.receiveSiteName)}`)
    .join("|");
  const receiveSitesKey = receiveSiteOptions.map((site) => site.value).join("|");
  const [groupReceiveSites, setGroupReceiveSites] = useState<Record<string, string>>(
    () => initialGroupReceiveSites(rawGroups, receiveSiteOptions),
  );
  const groupKeys = rawGroups.map((item, index) => splitGroupKey(item, index)).join("|");
  const activeGroupKey = group.buyerTaskGroupKey ?? "";
  const [expandedGroupKeys, setExpandedGroupKeys] = useState<Record<string, boolean>>(
    () =>
      Object.fromEntries(
        displayGroups.map((item, index) => {
          const key = item.buyerTaskGroupKey ?? item.id;
          return [key, activeGroupKey ? key === activeGroupKey : index === 0];
        }),
      ),
  );
  const isPublished = task?.status === "inquiry_published";
  const canPublish =
    Boolean(task) &&
    !isPublished &&
    rawDetails.length > 0 &&
    rawGroups.length > 0 &&
    receiveSiteOptions.length > 0 &&
    rawGroups.every((item, index) => Boolean(groupReceiveSites[splitGroupKey(item, index)]));
  const publishGroups = task ? buildBuyerTaskPublishGroups(task, groupReceiveSites, receiveSiteOptions) : [];

  function selectGroupReceiveSite(groupKey: string, site: string) {
    setGroupReceiveSites((current) => ({ ...current, [groupKey]: site }));
  }

  function toggleGroupExpanded(groupKey: string) {
    setExpandedGroupKeys((current) => ({ ...current, [groupKey]: !(current[groupKey] ?? false) }));
  }

  useEffect(() => {
    setGroupReceiveSites((current) => {
      const next: Record<string, string> = {};
      for (const [index, item] of rawGroups.entries()) {
        const key = splitGroupKey(item, index);
        const currentValue = current[key];
        next[key] = receiveSiteOptions.some((site) => site.value === currentValue)
          ? currentValue
          : receiveSiteValueFromGroup(item, receiveSiteOptions);
      }
      return next;
    });
  }, [groupSelectionKey, receiveSitesKey, task?.id]);

  useEffect(() => {
    setExpandedGroupKeys((current) => {
      const next: Record<string, boolean> = {};
      for (const [index, item] of displayGroups.entries()) {
        const key = item.buyerTaskGroupKey ?? item.id;
        next[key] = current[key] ?? (activeGroupKey ? key === activeGroupKey : index === 0);
      }
      return next;
    });
  }, [activeGroupKey, displayGroupKey, groupKeys, task?.id]);

  if (!task) {
    return (
      <section className="purchase-workbench-task-card" data-kind="split">
        <div className="purchase-workbench-task-card-main">
          <div className="purchase-workbench-task-card-title">
            <strong>拆单处理</strong>
            <span className="purchase-workbench-status" data-tone={group.statusTone}>
              {group.statusLabel}
            </span>
          </div>
          <p>当前工作台未同步到可直接提交的采购任务，请刷新采购工作台后再处理拆单。</p>
        </div>
        <button disabled type="button">
          <Send size={14} />
          <span>等待任务同步</span>
        </button>
      </section>
    );
  }

  return (
    <section className="purchase-workbench-split-card">
      <div className="purchase-workbench-task-card-main">
        <div className="purchase-workbench-task-card-title">
          <strong>拆单处理</strong>
          <span className="purchase-workbench-status" data-tone={group.statusTone}>
            {group.statusLabel}
          </span>
        </div>
        <p>选择每个固定分组的收货地区后提交，系统会按 ERP 规则自动进入询价或已有价直采派单。</p>
        <dl>
          <div>
            <dt>明细</dt>
            <dd>{displayDetailCount} 条</dd>
          </div>
          <div>
            <dt>固定分组</dt>
            <dd>{displayGroups.length} 个</dd>
          </div>
          <div>
            <dt>询价时效</dt>
            <dd>{task.quoteTtlHours ?? 24} 小时</dd>
          </div>
          <div>
            <dt>后续流向</dt>
            <dd>{group.routeStatusLabel ?? "ERP判定"}</dd>
          </div>
        </dl>
      </div>
      <div className="purchase-workbench-split-groups">
        {displayGroups.map((item, index) => {
          const key = item.buyerTaskGroupKey ?? item.id;
          const rawGroup = rawGroups.find((candidate, candidateIndex) => splitGroupKey(candidate, candidateIndex) === key);
          const currentSite =
            groupReceiveSites[key] ??
            (rawGroup ? receiveSiteValueFromGroup(rawGroup, receiveSiteOptions) : receiveSiteOptions[0]?.value);
          const name =
            item.buyerTaskGroupName ??
            (item.ruleLabel && item.ruleLabel !== "未同步规则类别" ? item.ruleLabel : item.label) ??
            `拆单分组 ${index + 1}`;
          const groupDetails = item.details;
          const isExpanded = expandedGroupKeys[key] ?? false;
          return (
            <section className="purchase-workbench-split-group" data-active={key === activeGroupKey} key={`${key}:${index}`}>
              <div className="buyer-task-group-main">
                <button
                  aria-expanded={isExpanded}
                  className="buyer-task-group-toggle"
                  type="button"
                  onClick={() => toggleGroupExpanded(key)}
                >
                  {isExpanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                  <span className="buyer-task-group-summary">
                    <strong>{name}</strong>
                    <span>{groupDetails.length} 条明细</span>
                  </span>
                </button>
                <div className="buyer-task-site-toggle" role="radiogroup" aria-label={`${name}收货地区`}>
                  {receiveSiteOptions.map((site) => (
                    <button
                      aria-checked={currentSite === site.value}
                      className="workflow-secondary-button compact"
                      data-active={currentSite === site.value}
                      disabled={isPublished}
                      key={site.value}
                      role="radio"
                      type="button"
                      onClick={() => selectGroupReceiveSite(key, site.value)}
                    >
                      <span>{site.label}</span>
                    </button>
                  ))}
                </div>
              </div>
              {isExpanded ? (
                <div className="workflow-detail-table buyer-task-group-detail-table">
                  <div className="workflow-detail-row" data-header="true">
                    <span>序号</span>
                    <span>名称</span>
                    <span>规格</span>
                    <span>数量</span>
                    <span>备注</span>
                  </div>
                  {groupDetails.map((detail, detailIndex) => (
                    <div
                      className="workflow-detail-row"
                      key={`${key}:${detail.id}:${detailIndex}`}
                    >
                      <span>{detailIndex + 1}</span>
                      <strong>{detail.itemName}</strong>
                      <span>{detail.specification}</span>
                      <span>{detail.quantityLabel}</span>
                      <span>{detail.partNo ?? item.materialTypeLabel}</span>
                    </div>
                  ))}
                  {groupDetails.length === 0 ? <div className="workflow-detail-empty">当前分组暂无明细。</div> : null}
                </div>
              ) : null}
            </section>
          );
        })}
      </div>
      <div className="purchase-workbench-split-actions">
        <button
          className="workflow-primary-button"
          disabled={busy || !canPublish}
          type="button"
          onClick={() => onPublish(task, publishGroups)}
        >
          {busy ? <Loader2 className="spin" size={16} /> : <Send size={16} />}
          <span>{isPublished ? "已发布" : "确认拆单，按ERP规则询价/派单"}</span>
        </button>
      </div>
    </section>
  );
}

function PurchaseWorkbenchTaskComponents({
  busy,
  group,
  relatedGroups,
  receiveSites,
  todoOnly = false,
  onAction,
  onPublishSplit,
}: {
  busy: boolean;
  group: PurchaseWorkbenchGroup;
  relatedGroups: PurchaseWorkbenchGroup[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  todoOnly?: boolean;
  onAction: (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => void;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
}) {
  const components = purchaseWorkbenchTaskComponents(group);
  if (group.statusTone === "pending") {
    return (
      <div className="purchase-workbench-task-components">
        <PurchaseWorkbenchSplitTaskCard
          busy={busy}
          group={group}
          relatedGroups={relatedGroups}
          receiveSites={receiveSites}
          onPublish={onPublishSplit}
        />
      </div>
    );
  }
  return (
    <div className="purchase-workbench-task-components">
      {components.map((component) => (
        <section className="purchase-workbench-task-card" data-kind={component.kind} key={component.kind}>
          <div className="purchase-workbench-task-card-main">
            <div className="purchase-workbench-task-card-title">
              <strong>{component.title}</strong>
              <span className="purchase-workbench-status" data-tone={group.statusTone}>
                {component.statusLabel}
              </span>
            </div>
            <p>{component.summary}</p>
            <dl>
              {component.meta.map((item) => (
                <div key={item.label}>
                  <dt>{item.label}</dt>
                  <dd>{item.value || "-"}</dd>
                </div>
              ))}
            </dl>
          </div>
          {todoOnly ? null : (
            <button disabled={busy} type="button" onClick={() => onAction(group, component.action)}>
              <Send size={14} />
              <span>{component.actionLabel}</span>
            </button>
          )}
        </section>
      ))}
    </div>
  );
}

function PurchaseWorkbenchSupplierProgressList({
  busy = false,
  supplierTasks,
  title = "供应商询价状态",
  defaultExpanded = true,
  collapsible = false,
  onOpenQuote,
  onFollowup,
  onReportException,
}: {
  busy?: boolean;
  supplierTasks: PurchaseWorkbenchSupplierTask[];
  title?: string;
  defaultExpanded?: boolean;
  collapsible?: boolean;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
  onFollowup?: (task: PurchaseWorkbenchSupplierTask) => void;
  onReportException?: (task: PurchaseWorkbenchSupplierTask) => void;
}) {
  const [expanded, setExpanded] = useState(defaultExpanded);
  if (supplierTasks.length === 0) {
    return null;
  }
  const isAcceptanceQueue = title.includes("接单");
  const doneCount = isAcceptanceQueue
    ? supplierTasks.filter(purchaseWorkbenchSupplierTaskIsAccepted).length
    : supplierTasks.filter(purchaseWorkbenchSupplierTaskHasQuote).length;
  const headerSummary = `${doneCount}/${supplierTasks.length} ${isAcceptanceQueue ? "已接单" : "已完成"}`;
  return (
    <section className="purchase-workbench-supplier-progress">
      {collapsible ? (
        <button
          aria-expanded={expanded}
          className="purchase-workbench-supplier-progress-toggle"
          type="button"
          onClick={() => setExpanded((current) => !current)}
        >
          {expanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
          <strong>{title}</strong>
          <span>{headerSummary}</span>
        </button>
      ) : (
        <div className="purchase-workbench-supplier-progress-toggle" data-static="true">
          <ClipboardList size={16} />
          <strong>{title}</strong>
          <span>{headerSummary}</span>
        </div>
      )}
      {expanded ? (
        <div className="purchase-workbench-supplier-list">
          {supplierTasks.map((task) => (
            <div className="purchase-workbench-supplier-row" key={task.id}>
              <div>
                <strong>{task.supplierName}</strong>
                <span>{[task.supplierCode, task.priorityIndex ? `优先级 ${task.priorityIndex}` : ""].filter(Boolean).join(" / ") || "-"}</span>
              </div>
              <div>
                <strong>{task.statusLabel}</strong>
                <span>{task.quotedAt ? `报价 ${formatDateTime(task.quotedAt)}` : task.deadlineAt ? `截止 ${formatDateTime(task.deadlineAt)}` : "-"}</span>
              </div>
              <div>
                <strong>{formatNumber(task.finalConfirmedPrice)}</strong>
                <span>
                  {task.deliveryDate
                    ? task.deliveryDate
                    : task.deliveryDays
                      ? `${task.deliveryDays} 天`
                      : task.submittedAt
                        ? `提交 ${formatDateTime(task.submittedAt)}`
                        : task.closedAt
                          ? `关闭 ${formatDateTime(task.closedAt)}`
                          : "-"}
                </span>
              </div>
              {(onFollowup || onReportException) && purchaseWorkbenchSupplierTaskIsAccepted(task) ? (
                <div className="purchase-workbench-supplier-actions">
                  {onFollowup ? (
                    <button
                      className="workflow-secondary-button compact"
                      disabled={busy}
                      type="button"
                      onClick={() => onFollowup(task)}
                    >
                      <Send size={14} />
                      <span>跟单</span>
                    </button>
                  ) : null}
                  {onReportException ? (
                    <button
                      className="workflow-secondary-button compact danger"
                      disabled={busy}
                      type="button"
                      onClick={() => onReportException(task)}
                    >
                      <AlertTriangle size={14} />
                      <span>异常上报</span>
                    </button>
                  ) : null}
                </div>
              ) : task.quoteNotification ? (
                <button
                  className="workflow-secondary-button compact"
                  type="button"
                  onClick={() => onOpenQuote(task.quoteNotification as BuyerQuoteNotification)}
                >
                  <Eye size={14} />
                  <span>查看明细</span>
                </button>
              ) : (
                <span className="purchase-workbench-supplier-placeholder">-</span>
              )}
            </div>
          ))}
        </div>
      ) : null}
    </section>
  );
}

function fallbackPurchaseWorkbenchSupplierTasks(group: PurchaseWorkbenchGroup) {
  if (!["pending", "active"].includes(group.statusTone)) {
    return [];
  }
  const names =
    group.candidateSupplierNames?.length
      ? group.candidateSupplierNames
      : group.supplierName
        ? [group.supplierName]
        : [];
  return names.map((name, index) => ({
    id: `fallback:${group.id}:${name}:${index}`,
    supplierName: name,
    status: group.statusLabel,
    statusLabel: group.statusTone === "active" ? "待报价" : group.statusLabel,
    deadlineAt: group.deadlineLabel ?? null,
    quoteNotification: null,
  }));
}

function purchaseWorkbenchOrderSupplierTasks(order: PurchaseWorkbenchOrderNode) {
  const tasks = order.groups.flatMap((group) =>
    [...fallbackPurchaseWorkbenchSupplierTasks(group), ...(group.supplierTasks ?? [])],
  );
  return mergePurchaseWorkbenchSupplierTasks(tasks).sort((left, right) => {
    const leftPriority = left.priorityIndex ?? Number.MAX_SAFE_INTEGER;
    const rightPriority = right.priorityIndex ?? Number.MAX_SAFE_INTEGER;
    if (leftPriority !== rightPriority) {
      return leftPriority - rightPriority;
    }
    return left.supplierName.localeCompare(right.supplierName, "zh-CN");
  });
}

function purchaseWorkbenchOrderDeliveryDetails(order: PurchaseWorkbenchOrderNode) {
  const byId = new Map<string, PurchaseWorkbenchDetail>();
  for (const group of order.groups) {
    for (const detail of group.details) {
      const key = `${detail.id}:${detail.itemName}:${detail.specification}`;
      if (!byId.has(key)) {
        byId.set(key, detail);
      }
    }
  }
  return Array.from(byId.values());
}

function PurchaseWorkbenchOrderDeliveryDetailTable({ order }: { order: PurchaseWorkbenchOrderNode }) {
  const details = purchaseWorkbenchOrderDeliveryDetails(order);
  if (details.length === 0) {
    return <div className="purchase-workbench-detail-empty">当前订单未同步到发货明细。</div>;
  }
  return (
    <div className="purchase-workbench-order-delivery">
      <table className="purchase-workbench-detail-table">
        <thead>
          <tr>
            <th>物料</th>
            <th>总数</th>
            <th>已发</th>
            <th>已入</th>
          </tr>
        </thead>
        <tbody>
          {details.map((detail, index) => (
            <tr key={`${detail.id}:${index}`}>
              <td>
                <strong>{detail.itemName}</strong>
                <span>{[detail.partNo, detail.moldNo].filter(Boolean).join(" / ") || detail.specification}</span>
              </td>
              <td>{detail.totalQuantityLabel}</td>
              <td>
                <strong>{detail.deliveredQuantityLabel}</strong>
                <span>{detail.statusLabel}</span>
              </td>
              <td>
                <strong>{detail.inboundQuantityLabel}</strong>
                <span>{detail.warehouseStatusLabel}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function purchaseWorkbenchOrderGroupForSupplierTask(
  order: PurchaseWorkbenchOrderNode,
  task: PurchaseWorkbenchSupplierTask,
) {
  const group = (
    order.groups.find((group) => group.orderSupplierIds?.includes(task.id)) ??
    order.groups.find((group) => group.supplierTasks?.some((item) => item.id === task.id)) ??
    order.groups[0]
  );
  if (!group) {
    return null;
  }
  const orderSupplierIds = Array.from(new Set([task.id, ...(group.orderSupplierIds ?? [])].filter(Boolean)));
  return {
    ...group,
    orderSupplierIds,
    supplierCode: task.supplierCode || group.supplierCode,
    supplierName: task.supplierName || group.supplierName,
    supplierTasks: mergePurchaseWorkbenchSupplierTasks([task, ...(group.supplierTasks ?? [])]),
  };
}

function firstOrderRecordText(order: ProcurementOrderAssignment, keys: string[]) {
  const assignmentRecord = order as unknown as Record<string, unknown>;
  const orderRecord = getRecord(order.order) ?? {};
  const orderPayload = getRecord(orderRecord.payload) ?? {};
  return firstCompactText([assignmentRecord, order.payload, order.reply, orderRecord, orderPayload], keys);
}

function buyerFollowupExceptionPayload(
  order: ProcurementOrderAssignment,
  input: {
    exceptionType: string;
    severity: string;
    partName: string;
    reason: string;
    expectedAction: string;
  },
) {
  const taskId = firstOrderRecordText(order, ["taskId", "task_id", "followupTaskId", "followup_task_id"]);
  const dispatchId = firstOrderRecordText(order, ["dispatchId", "dispatch_id", "erpDispatchId", "erp_dispatch_id"]);
  const orderNo = firstOrderRecordText(order, ["orderNo", "order_no", "purchaseOrderNo", "purchase_order_no"]);
  const requestNo = firstOrderRecordText(order, ["requestNo", "request_no"]);
  const requestKey = firstOrderRecordText(order, ["requestKey", "request_key"]);
  const externalOrderId = firstOrderRecordText(order, ["externalOrderId", "external_order_id", "erpOrderId", "erp_order_id"]);
  const deliveryDate = supplierOrderDeliveryDate(order);
  const reason = input.reason.trim();
  const expectedAction = input.expectedAction.trim();
  const partName = input.partName.trim();
  const message = expectedAction ? `${reason}；期望处理：${expectedAction}` : reason;
  return cleanWorkbenchActionPayload({
    eventType: "followup_exception",
    status: "exception_reported",
    action: "report_exception",
    message,
    reason,
    severity: input.severity,
    exceptionType: input.exceptionType,
    partName,
    expectedAction,
    taskId,
    dispatchId,
    orderSupplierId: order.id,
    agentOrderSupplierId: order.id,
    purchaseOrderId: order.purchaseOrderId,
    orderId: externalOrderId ?? order.purchaseOrderId,
    externalOrderId,
    orderNo,
    requestNo,
    requestKey,
    supplierCode: order.supplierCode,
    supplierName: order.supplierName,
    deadlineDate: deliveryDate,
    exception: cleanWorkbenchActionPayload({
      exceptionType: input.exceptionType,
      severity: input.severity,
      partName,
      reason,
      expectedAction,
      deliveryDate,
    }),
  });
}

function buyerFollowupExceptionMessage(
  order: ProcurementOrderAssignment,
  input: {
    exceptionType: string;
    severity: string;
    partName: string;
    reason: string;
    expectedAction: string;
  },
) {
  const payload = buyerFollowupExceptionPayload(order, input);
  const orderLabel = String(payload.orderNo ?? payload.externalOrderId ?? order.id);
  const supplierLabel = [order.supplierName, order.supplierCode].filter(Boolean).join(" / ");
  return `请为采购订单 ${orderLabel} 上报交付异常。供应商：${supplierLabel || "未同步供应商"}。请使用下面的采购跟单payload调用 procurement_action.followup_status，并在回复中说明 ERP 是否已记录该异常。\n采购跟单payload：${JSON.stringify(payload)}`;
}

function BuyerFollowupExceptionForm({
  busy,
  order,
  submitted = false,
  onSubmit,
}: {
  busy: boolean;
  order: ProcurementOrderAssignment;
  submitted?: boolean;
  onSubmit: (content: string, displayContent?: string) => void;
}) {
  const [exceptionType, setExceptionType] = useState("delivery_delay");
  const [severity, setSeverity] = useState("normal");
  const [partName, setPartName] = useState("");
  const [reason, setReason] = useState("");
  const [expectedAction, setExpectedAction] = useState("");
  const orderLabel = firstOrderRecordText(order, ["orderNo", "order_no", "purchaseOrderNo", "purchase_order_no"]) ?? order.id;
  const canSubmit = reason.trim().length > 0;
  const disabled = busy || submitted;

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit || disabled) {
      return;
    }
    const message = buyerFollowupExceptionMessage(order, {
      exceptionType,
      severity,
      partName,
      reason,
      expectedAction,
    });
    onSubmit(message, `异常上报 ${orderLabel}，供应商：${order.supplierName || order.supplierCode || "未同步供应商"}。`);
  }

  return (
    <form
      className="supplier-action-section buyer-followup-exception-form"
      data-submitted={submitted ? "true" : undefined}
      onSubmit={submit}
    >
      <div className="buyer-followup-exception-title">
        <div>
          <h3>异常上报</h3>
          <span>{orderLabel} / {order.supplierName || order.supplierCode || "供应商"}</span>
        </div>
        <AlertTriangle size={18} />
      </div>
      <div className="buyer-followup-exception-grid">
        <label>
          <span>异常类型</span>
          <select value={exceptionType} disabled={disabled} onChange={(event) => setExceptionType(event.target.value)}>
            <option value="delivery_delay">交付延期</option>
            <option value="material_shortage">缺料</option>
            <option value="quality_risk">质量风险</option>
            <option value="logistics_risk">物流异常</option>
            <option value="other">其他异常</option>
          </select>
        </label>
        <label>
          <span>严重程度</span>
          <select value={severity} disabled={disabled} onChange={(event) => setSeverity(event.target.value)}>
            <option value="normal">一般</option>
            <option value="important">重要</option>
            <option value="urgent">紧急</option>
          </select>
        </label>
      </div>
      <label>
        <span>影响物料/零件</span>
        <input
          disabled={disabled}
          placeholder="可选，例如：导柱、五金件 A"
          value={partName}
          onChange={(event) => setPartName(event.target.value)}
        />
      </label>
      <label>
        <span>异常描述</span>
        <textarea
          disabled={disabled}
          placeholder="请说明异常事实、影响范围和当前状态"
          rows={3}
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
      </label>
      <label>
        <span>期望处理</span>
        <input
          disabled={disabled}
          placeholder="可选，例如：请供应商确认新交期并反馈补救措施"
          value={expectedAction}
          onChange={(event) => setExpectedAction(event.target.value)}
        />
      </label>
      <button className="workflow-secondary-button danger" disabled={disabled || !canSubmit} type="submit">
        <AlertTriangle size={16} />
        <span>{submitted ? "异常已提交" : "提交异常上报"}</span>
      </button>
    </form>
  );
}

function PurchaseWorkbenchOrderSupplierStatus({
  busy,
  order,
  todoOnly = false,
  onFollowup,
  onReportException,
  onOpenQuote,
}: {
  busy: boolean;
  order: PurchaseWorkbenchOrderNode;
  todoOnly?: boolean;
  onFollowup: (group: PurchaseWorkbenchGroup) => void;
  onReportException: (group: PurchaseWorkbenchGroup) => void;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
}) {
  const supplierTasks = purchaseWorkbenchVisibleSupplierTasks(order.statusTone, purchaseWorkbenchOrderSupplierTasks(order));
  const title =
    order.statusTone === "done"
      ? "接单供应商与发货明细"
      : order.statusTone === "accepting"
        ? "供应商接单队列"
        : order.statusTone === "success"
          ? "供应商报价状态"
          : "供应商询价状态";
  if (supplierTasks.length === 0) {
    return (
      <div className="purchase-workbench-detail-empty">
        当前订单还没有同步到供应商询价任务。
      </div>
    );
  }
  return (
    <div className="purchase-workbench-order-supplier-status">
      <PurchaseWorkbenchSupplierProgressList
        busy={busy}
        supplierTasks={supplierTasks}
        title={title}
        onFollowup={
          order.statusTone === "done"
            ? (task) => {
                const group = purchaseWorkbenchOrderGroupForSupplierTask(order, task);
                if (group) {
                  onFollowup(group);
                }
              }
            : undefined
        }
        onReportException={
          order.statusTone === "done"
            ? (task) => {
                const group = purchaseWorkbenchOrderGroupForSupplierTask(order, task);
                if (group) {
                  onReportException(group);
                }
              }
            : undefined
        }
        onOpenQuote={onOpenQuote}
      />
      {order.statusTone === "done" ? <PurchaseWorkbenchOrderDeliveryDetailTable order={order} /> : null}
    </div>
  );
}

function PurchaseWorkbenchGroupDetailContent({
  busy,
  group,
  relatedGroups,
  receiveSites,
  showSplitPanel,
  onOpenQuote,
  onPublishSplit,
}: {
  busy: boolean;
  group: PurchaseWorkbenchGroup;
  relatedGroups: PurchaseWorkbenchGroup[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  showSplitPanel: boolean;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
}) {
  const focusItems = purchaseWorkbenchGroupFocusItems(group);
  const supplierLabel = purchaseWorkbenchGroupSupplierLabel(group);
  const receiveLabel = purchaseWorkbenchGroupReceiveLabel(group);
  const reason = group.routeReason;
  if (showSplitPanel) {
    return (
      <div className="purchase-workbench-detail-content">
        <PurchaseWorkbenchSplitTaskCard
          busy={busy}
          group={group}
          relatedGroups={relatedGroups}
          receiveSites={receiveSites}
          onPublish={onPublishSplit}
        />
      </div>
    );
  }
  return (
    <div className="purchase-workbench-detail-content">
      <div className="purchase-workbench-focus">
        <div className="purchase-workbench-focus-title">
          <span>{purchaseWorkbenchGroupFocusTitle(group)}</span>
          <strong>{group.nextStepLabel}</strong>
        </div>
        <dl>
          {focusItems.map((item) => (
            <div key={item.label}>
              <dt>{item.label}</dt>
              <dd>{item.value || "-"}</dd>
            </div>
          ))}
        </dl>
        {reason ? <p>{reason}</p> : null}
      </div>
      <PurchaseWorkbenchSupplierProgressList
        supplierTasks={group.supplierTasks ?? []}
        defaultExpanded={false}
        collapsible
        onOpenQuote={onOpenQuote}
      />
      {group.details.length > 0 ? (
        <table className="purchase-workbench-detail-table">
          <thead>
            {group.statusTone === "pending" ? (
              <tr>
                <th>物料</th>
                <th>数量/规格</th>
                <th>拆单依据</th>
                <th>收货点</th>
              </tr>
            ) : group.statusTone === "active" ? (
              <tr>
                <th>物料</th>
                <th>数量</th>
                <th>询价对象</th>
                <th>状态/截止</th>
              </tr>
            ) : group.statusTone === "success" ? (
              <tr>
                <th>物料</th>
                <th>数量</th>
                <th>供应商/报价</th>
                <th>当前决策</th>
              </tr>
            ) : group.statusTone === "accepting" ? (
              <tr>
                <th>物料</th>
                <th>数量</th>
                <th>供应商</th>
                <th>接单状态</th>
              </tr>
            ) : (
              <tr>
                <th>物料</th>
                <th>总数</th>
                <th>已发</th>
                <th>已入</th>
              </tr>
            )}
          </thead>
          <tbody>
            {group.details.map((detail, index) => (
              <tr key={`${group.id}:${detail.id}:${index}`}>
                <td>
                  <strong>{detail.itemName}</strong>
                  <span>
                    {[detail.partNo, detail.moldNo]
                      .filter(Boolean)
                      .join(" / ") || "-"}
                  </span>
                </td>
                {group.statusTone === "pending" ? (
                  <>
                    <td>
                      <strong>{detail.quantityLabel}</strong>
                      <span>{detail.specification}</span>
                    </td>
                    <td>
                      <strong>{detail.splitTypeLabel}</strong>
                      <span>{detail.materialTypeLabel}</span>
                    </td>
                    <td>
                      <strong>{detail.receiveSiteName ?? receiveLabel}</strong>
                      <span>{group.routeStatusLabel ?? "确认后判定"}</span>
                    </td>
                  </>
                ) : group.statusTone === "active" ? (
                  <>
                    <td>{detail.quantityLabel}</td>
                    <td>
                      <strong>{supplierLabel}</strong>
                      <span>{group.orderSupplierIds?.length ? `${group.orderSupplierIds.length} 个供应商任务` : "-"}</span>
                    </td>
                    <td>
                      <strong>{detail.statusLabel}</strong>
                      <span>{group.deadlineLabel ?? "未同步截止"}</span>
                    </td>
                  </>
                ) : group.statusTone === "success" ? (
                  <>
                    <td>{detail.quantityLabel}</td>
                    <td>
                      <strong>{supplierLabel}</strong>
                      <span>{group.priceStatusLabel ?? "待确认"}</span>
                    </td>
                    <td>
                      <strong>{group.routeStatusLabel ?? detail.statusLabel}</strong>
                      <span>{group.routeReason ?? group.nextStepLabel}</span>
                    </td>
                  </>
                ) : group.statusTone === "accepting" ? (
                  <>
                    <td>{detail.quantityLabel}</td>
                    <td>
                      <strong>{supplierLabel}</strong>
                      <span>{group.dispatchIds?.join("、") || "未同步派发ID"}</span>
                    </td>
                    <td>
                      <strong>{detail.statusLabel}</strong>
                      <span>{group.nextStepLabel}</span>
                    </td>
                  </>
                ) : (
                  <>
                    <td>{detail.totalQuantityLabel}</td>
                    <td>
                      <strong>{detail.deliveredQuantityLabel}</strong>
                      <span>{detail.statusLabel}</span>
                    </td>
                    <td>
                      <strong>{detail.inboundQuantityLabel}</strong>
                      <span>{detail.warehouseStatusLabel}</span>
                    </td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div className="purchase-workbench-detail-empty">
          当前订单未同步到逐项明细，可先用物料会话继续追问。
        </div>
      )}
    </div>
  );
}

type ErpWorkbenchColumn = {
  label: string;
  keys: string[];
};

const ERP_SPLIT_DETAIL_COLUMNS: ErpWorkbenchColumn[] = [
  { label: "申请明细ID", keys: ["requestDetailId", "request_detail_id", "detailId", "detail_id", "id"] },
  { label: "申请ID", keys: ["requestId", "request_id"] },
  { label: "申请单号", keys: ["requestNo", "request_no"] },
  { label: "物料编码", keys: ["materialNo", "material_no", "itemCode", "item_code"] },
  { label: "物料名称", keys: ["materialName", "material_name", "itemName", "item_name"] },
  { label: "规格", keys: ["specification", "spec", "specRaw", "spec_raw"] },
  { label: "零件", keys: ["partName", "part_name", "partNo", "part_no"] },
  { label: "供应商ID", keys: ["supplierId", "supplier_id", "partnerId", "partner_id"] },
  { label: "供应商", keys: ["supplierName", "supplier_name", "partnerName", "partner_name"] },
  { label: "候选供应商", keys: ["candidateSupplierSummary", "candidate_supplier_summary"] },
  { label: "模具ID", keys: ["moldId", "mold_id"] },
  { label: "模号", keys: ["moldNo", "mold_no"] },
  { label: "业务类型", keys: ["bizType", "biz_type", "procurementStrategy", "procurement_strategy"] },
  { label: "材料类型", keys: ["materialType", "material_type", "materialCategory", "material_category"] },
  { label: "价格状态", keys: ["priceStatusLabel", "price_status_label", "priceStatus", "price_status"] },
  { label: "处理方式", keys: ["processTypeLabel", "process_type_label", "processType", "process_type"] },
  { label: "收货方式", keys: ["receiveMode", "receive_mode"] },
  { label: "收货点", keys: ["receiveSiteName", "receive_site_name"] },
  { label: "需求数量", keys: ["quantity", "qty"] },
  { label: "已下单数量", keys: ["orderedQuantity", "ordered_quantity"] },
  { label: "剩余数量", keys: ["remainingQuantity", "remaining_quantity"] },
  { label: "重量", keys: ["weight"] },
  { label: "单价", keys: ["unitPrice", "unit_price"] },
  { label: "金额", keys: ["totalAmount", "total_amount", "totalPrice", "total_price"] },
];

const ERP_SPLIT_GROUP_SUMMARY_FIELDS: ErpWorkbenchColumn[] = [
  { label: "分组Key", keys: ["groupKey", "group_key"] },
  { label: "分组号", keys: ["groupNo", "group_no", "splitGroupNo", "split_group_no"] },
  { label: "分组名称", keys: ["groupName", "group_name", "categoryName", "category_name"] },
  { label: "供应商ID", keys: ["supplierId", "supplier_id", "partnerId", "partner_id"] },
  { label: "供应商", keys: ["supplierName", "supplier_name", "partnerName", "partner_name"] },
  { label: "候选供应商", keys: ["candidateSupplierSummary", "candidate_supplier_summary"] },
  { label: "模具ID", keys: ["moldId", "mold_id"] },
  { label: "模号", keys: ["moldNo", "mold_no"] },
  { label: "业务类型", keys: ["bizType", "biz_type"] },
  { label: "规则类别", keys: ["categoryName", "category_name", "ruleCategory", "rule_category"] },
  { label: "拆单状态", keys: ["splitStatusLabel", "split_status_label", "splitStatus", "split_status"] },
  { label: "分组状态", keys: ["groupStatus", "group_status"] },
  { label: "价格状态", keys: ["priceStatusLabel", "price_status_label", "priceStatus", "price_status"] },
  { label: "处理方式", keys: ["processTypeLabel", "process_type_label", "processType", "process_type"] },
  { label: "动作", keys: ["actionLabel", "action_label", "actionType", "action_type"] },
  { label: "收货方式", keys: ["receiveMode", "receive_mode"] },
  { label: "收货点ID", keys: ["receiveSiteId", "receive_site_id"] },
  { label: "收货点", keys: ["receiveSiteName", "receive_site_name"] },
  { label: "收货点类型", keys: ["receiveSiteType", "receive_site_type"] },
  { label: "收货地址", keys: ["receiveAddressSnapshot", "receive_address_snapshot"] },
  { label: "明细数", keys: ["detailCount", "detail_count"] },
  { label: "总数量", keys: ["totalQuantity", "total_quantity"] },
  { label: "总金额", keys: ["totalAmount", "total_amount"] },
];

function buyerTaskSplitDetail(task: BuyerProcurementTask | undefined): Record<string, unknown> | null {
  if (!task) {
    return null;
  }
  const erpPayload = getRecord(task.erpPayload);
  return getRecord(erpPayload?.splitDetail) ?? getRecord((task as Record<string, unknown>).splitDetail);
}

function buyerTaskOriginalSplitDetails(task: BuyerProcurementTask | undefined) {
  const splitDetail = buyerTaskSplitDetail(task);
  for (const value of [splitDetail?.pendingDetails, splitDetail?.details, splitDetail?.items, splitDetail?.rows]) {
    const rows = getRecordArray(value);
    if (rows.length > 0) {
      return rows;
    }
  }
  return [];
}

function buyerTaskOriginalSplitGroups(task: BuyerProcurementTask | undefined) {
  const splitDetail = buyerTaskSplitDetail(task);
  for (const value of [splitDetail?.groups, splitDetail?.splitGroups, splitDetail?.dispatchGroups]) {
    const groups = getRecordArray(value);
    if (groups.length > 0) {
      return groups;
    }
  }
  return [];
}

function splitDetailId(detail: Record<string, unknown>) {
  const value = detail.requestDetailId ?? detail.request_detail_id ?? detail.detailId ?? detail.detail_id ?? detail.id;
  return value === null || value === undefined || value === "" ? null : String(value);
}

function rawSplitGroupDetails(group: Record<string, unknown>, allDetails: Record<string, unknown>[]) {
  const directDetails = getRecordArray(group.pendingDetails)
    .concat(getRecordArray(group.details))
    .concat(getRecordArray(group.detailList))
    .concat(getRecordArray(group.rows));
  if (directDetails.length > 0) {
    return directDetails;
  }
  const detailIds = Array.isArray(group.detailIds)
    ? group.detailIds.map((item) => String(item))
    : [];
  if (detailIds.length > 0) {
    const wanted = new Set(detailIds);
    return allDetails.filter((detail) => {
      const id = splitDetailId(detail);
      return id ? wanted.has(id) : false;
    });
  }
  const indexes = Array.isArray(group.detailIndexes) ? group.detailIndexes : [];
  if (indexes.length > 0) {
    return indexes
      .map((value) => {
        const index = Number(value);
        return Number.isInteger(index) && index >= 0 && index < allDetails.length ? allDetails[index] : null;
      })
      .filter((item): item is Record<string, unknown> => Boolean(item));
  }
  return allDetails;
}

function rawValueText(value: unknown): string {
  if (value === null || value === undefined || value === "") {
    return "-";
  }
  if (Array.isArray(value)) {
    return value.map(rawValueText).join("、") || "-";
  }
  if (typeof value === "object") {
    return JSON.stringify(value);
  }
  return String(value);
}

function erpColumnValueText(record: Record<string, unknown>, column: ErpWorkbenchColumn) {
  for (const key of column.keys) {
    const value = record[key];
    if (value !== null && value !== undefined && value !== "") {
      return rawValueText(value);
    }
  }
  return "-";
}

function PurchaseWorkbenchSplitGroupDetailTree({ group }: { group: PurchaseWorkbenchGroup }) {
  const task = group.buyerTask;
  const originalGroups = buyerTaskOriginalSplitGroups(task);
  const originalDetails = buyerTaskOriginalSplitDetails(task);
  if (!task || (originalGroups.length === 0 && originalDetails.length === 0)) {
    return <div className="workflow-detail-empty">当前任务没有同步到 ERP 原始拆单表。</div>;
  }
  const groups = originalGroups.length > 0
    ? originalGroups
    : [
        {
          groupKey: "erp-original-details",
          categoryName: "ERP原始明细",
          detailCount: originalDetails.length,
          detailIndexes: originalDetails.map((_, index) => index),
        },
      ];
  return (
    <div className="purchase-workbench-split-detail-tree">
      {groups.map((item, index) => {
        const title =
          plainText(item.categoryName ?? item.groupName ?? item.groupKey ?? item.groupNo, "") ||
          `拆单分组 ${index + 1}`;
        const groupDetails = rawSplitGroupDetails(item, originalDetails);
        return (
          <section className="purchase-workbench-split-detail-group" key={`${item.id}:${index}`}>
            <div className="purchase-workbench-split-detail-group-title">
              <strong>{title}</strong>
              <span>ERP原始分组</span>
              <span>{groupDetails.length} 条明细</span>
            </div>
            <dl className="purchase-workbench-split-raw-group-fields">
              {ERP_SPLIT_GROUP_SUMMARY_FIELDS.map((column) => (
                <div key={`${index}:${column.label}`}>
                  <dt>{column.label}</dt>
                  <dd>{erpColumnValueText(item, column)}</dd>
                </div>
              ))}
            </dl>
            {groupDetails.length > 0 ? (
              <div className="workflow-detail-table purchase-workbench-split-raw-table">
                <div className="workflow-detail-row" data-header="true">
                  {ERP_SPLIT_DETAIL_COLUMNS.map((column) => (
                    <span key={column.label}>{column.label}</span>
                  ))}
                </div>
                {groupDetails.map((detail, detailIndex) => (
                  <div className="workflow-detail-row" key={`${index}:${splitDetailId(detail) ?? detailIndex}`}>
                    {ERP_SPLIT_DETAIL_COLUMNS.map((column) => (
                      <span key={`${detailIndex}:${column.label}`}>{erpColumnValueText(detail, column)}</span>
                    ))}
                  </div>
                ))}
              </div>
            ) : (
              <div className="workflow-detail-empty">ERP 原始分组没有明细。</div>
            )}
          </section>
        );
      })}
    </div>
  );
}

function isPendingBuyerTaskSplitGroup(group: PurchaseWorkbenchGroup) {
  return group.statusTone === "pending" && Boolean(group.buyerTask?.id);
}

function purchaseWorkbenchRelatedSplitGroups(
  order: PurchaseWorkbenchOrderNode,
  group: PurchaseWorkbenchGroup,
) {
  if (!isPendingBuyerTaskSplitGroup(group) || !group.buyerTask?.id) {
    return [group];
  }
  const relatedGroups = order.groups.filter(
    (item) => item.statusTone === "pending" && item.buyerTask?.id === group.buyerTask?.id,
  );
  return relatedGroups.length > 0 ? relatedGroups : [group];
}

function shouldRenderPurchaseWorkbenchGroup(
  order: PurchaseWorkbenchOrderNode,
  group: PurchaseWorkbenchGroup,
) {
  if (!isPendingBuyerTaskSplitGroup(group) || !group.buyerTask?.id) {
    return true;
  }
  return purchaseWorkbenchRelatedSplitGroups(order, group)[0]?.id === group.id;
}

function purchaseWorkbenchRelatedDetailCount(groups: PurchaseWorkbenchGroup[]) {
  return groups.reduce((sum, item) => sum + item.details.length, 0);
}

function PurchaseWorkbenchPanel({
  busy,
  error,
  loading,
  orders,
  receiveSites,
  snapshot,
  synced,
  todoOnly = false,
  onAction,
  onOpenQuote,
  onPublishSplit,
  onRefresh,
}: {
  busy: boolean;
  error: string;
  loading: boolean;
  orders: ProcurementPurchaseOrder[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  snapshot: PurchaseWorkbenchSnapshot;
  synced: boolean;
  todoOnly?: boolean;
  onAction: (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => void;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
  onPublishSplit: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
  onRefresh: () => void;
}) {
  const [expandedProjects, setExpandedProjects] = useState<Record<string, boolean>>({});
  const [expandedOrders, setExpandedOrders] = useState<Record<string, boolean>>({});
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({});
  const [activeSplitGroupId, setActiveSplitGroupId] = useState<string | null>(null);

  const isProjectExpanded = (id: string) => expandedProjects[id] ?? true;
  const isOrderExpanded = (id: string) => expandedOrders[id] ?? true;
  const isGroupExpanded = (id: string) => expandedGroups[id] ?? false;

  function toggleProject(id: string) {
    setExpandedProjects((current) => ({ ...current, [id]: !(current[id] ?? true) }));
  }

  function toggleOrder(id: string) {
    setExpandedOrders((current) => ({ ...current, [id]: !(current[id] ?? true) }));
  }

  function toggleGroup(id: string) {
    setActiveSplitGroupId((current) => (current === id ? null : current));
    setExpandedGroups((current) => ({ ...current, [id]: !(current[id] ?? false) }));
  }

  function handlePrimaryAction(group: PurchaseWorkbenchGroup) {
    const action = purchaseWorkbenchPrimaryAction(group);
    if (action === "split") {
      setActiveSplitGroupId(group.id);
      setExpandedGroups({ [group.id]: true });
      return;
    }
    onAction(group, action);
  }

  const syncing = loading || !synced;
  const showSnapshot = synced && snapshot.groupCount > 0;
  const materialLabelsByOrderLabel = useMemo(() => {
    const labelsByOrder = new Map<string, string[]>();
    for (const order of orders) {
      const labels = purchaseWorkbenchMaterialTypeLabelsFromOrder(order);
      if (labels.length <= 0) {
        continue;
      }
      [
        purchaseOrderDisplayLabel(order),
        order.orderNo,
        order.requestNo,
        order.externalOrderId,
        order.requestKey,
      ]
        .map((value) => value?.trim())
        .filter((value): value is string => Boolean(value))
        .forEach((label) => labelsByOrder.set(label, labels));
    }
    return labelsByOrder;
  }, [orders]);

  function orderMaterialTypeLabels(order: PurchaseWorkbenchOrderNode) {
    if (order.materialTypeLabels.length > 0) {
      return order.materialTypeLabels;
    }
    const label = order.label.trim();
    const mappedLabels = materialLabelsByOrderLabel.get(label);
    if (mappedLabels && mappedLabels.length > 0) {
      return mappedLabels;
    }
    const matchedOrder = orders.find((item) =>
      [item.orderNo, item.requestNo, item.externalOrderId, item.requestKey]
        .map((value) => value?.trim())
        .includes(label),
    );
    const payload = getRecord(matchedOrder?.payload);
    const details = getRecordArray(payload?.details);
    const materialLabel = materialGroupLabel(null, details, "物料");
    if (!materialLabel || materialLabel === "物料") {
      return [];
    }
    const deadlineLabel = purchaseWorkbenchDeadlineLabel([payload], details);
    return [materialLabel.includes("钢料") && deadlineLabel ? `${materialLabel} · 交期 ${deadlineLabel}` : materialLabel];
  }

  return (
    <section className="workflow-action-panel purchase-workbench-panel">
      <div className="purchase-workbench-alert">
        <div className="purchase-workbench-alert-icon">
          <ClipboardList size={17} />
        </div>
        <div>
          <strong>
            {syncing
              ? "正在同步采购数据"
              : snapshot.followupCount > 0
                ? `${snapshot.followupCount}个采购事项待处理`
                : "当前没有待处理采购事项"}
          </strong>
          <span>{syncing ? "请稍候" : `共 ${snapshot.groupCount} 个物料组`}</span>
        </div>
        <button
          aria-label="刷新采购工作台"
          className="purchase-workbench-refresh"
          disabled={busy || loading}
          title="刷新采购工作台"
          type="button"
          onClick={onRefresh}
        >
          <RefreshCw className={loading ? "spin" : undefined} size={16} />
        </button>
      </div>
      {error ? <div className="purchase-workbench-error">{error}</div> : null}
      {!synced ? <div className="buyer-workbench-empty">采购数据同步中，请稍候。</div> : null}
      {showSnapshot ? (
        <div className="purchase-workbench-tree">
          {snapshot.projects.map((project) => (
            <section className="purchase-workbench-project" key={project.id}>
              <button
                aria-expanded={isProjectExpanded(project.id)}
                className="purchase-workbench-node project"
                type="button"
                onClick={() => toggleProject(project.id)}
              >
                {isProjectExpanded(project.id) ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                <strong>{project.label}</strong>
                <span>{project.progressLabel}</span>
                <span className="purchase-workbench-status" data-tone={project.statusTone}>
                  {project.statusLabel}
                </span>
              </button>
              {isProjectExpanded(project.id) ? (
                <div className="purchase-workbench-order-list">
                  {project.orders.map((order) => {
                    const visibleGroups = order.groups.filter((group) => shouldRenderPurchaseWorkbenchGroup(order, group));
                    const splitGroups = visibleGroups.filter(isPendingBuyerTaskSplitGroup);
                    const showSplitGroups = splitGroups.length > 0;
                    return (
                    <section className="purchase-workbench-order" key={order.id}>
                      <button
                        aria-expanded={isOrderExpanded(order.id)}
                        className="purchase-workbench-node order"
                        type="button"
                        onClick={() => toggleOrder(order.id)}
                      >
                        {isOrderExpanded(order.id) ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
                        <div className="purchase-workbench-order-title">
                          <strong>{order.label}</strong>
                          {orderMaterialTypeLabels(order).map((label) => (
                            <span className="purchase-workbench-material-tag" key={`${order.id}:${label}`}>
                              {label}
                            </span>
                          ))}
                        </div>
                        <span>{order.progressLabel}</span>
                        <span className="purchase-workbench-status" data-tone={order.statusTone}>
                          {order.statusLabel}
                        </span>
                      </button>
                      {isOrderExpanded(order.id) ? (
                        showSplitGroups ? (
                        <div className="purchase-workbench-group-list">
                          {splitGroups.map((group) => {
                            if (!shouldRenderPurchaseWorkbenchGroup(order, group)) {
                              return null;
                            }
                            const relatedGroups = purchaseWorkbenchRelatedSplitGroups(order, group);
                            const isPendingSplitGroup = isPendingBuyerTaskSplitGroup(group);
                            const detailCount = isPendingSplitGroup
                              ? purchaseWorkbenchRelatedDetailCount(relatedGroups)
                              : group.details.length;
                            const fixedGroupCount = relatedGroups.length;
                            const primaryAction = purchaseWorkbenchPrimaryAction(group);
                            const title = isPendingSplitGroup ? "拆单处理" : group.ruleLabel || group.label;
                            const canShowPrimaryAction = !todoOnly || primaryAction !== "materials";
                            return (
                              <div className="purchase-workbench-group" key={group.id}>
                                <div className="purchase-workbench-group-main">
                                  <div className="purchase-workbench-group-title">
                                    <strong>{title}</strong>
                                  </div>
                                  <span>{isPendingSplitGroup ? `${fixedGroupCount}个固定分组` : group.progressLabel}</span>
                                  <span>{detailCount}条明细</span>
                                  <span className="purchase-workbench-status" data-tone={group.statusTone}>
                                    {group.statusLabel}
                                  </span>
                                  {group.supplierName ? <em>{group.supplierName}</em> : null}
                                </div>
                                <div className="purchase-workbench-actions">
                                  <button
                                    aria-expanded={isGroupExpanded(group.id)}
                                    type="button"
                                    onClick={() => toggleGroup(group.id)}
                                  >
                                    <Eye size={14} />
                                    <span>明细</span>
                                  </button>
                                  {todoOnly ? null : (
                                    <button
                                      disabled={busy}
                                      type="button"
                                      onClick={() => onAction(group, "materials")}
                                    >
                                      <ClipboardList size={14} />
                                      <span>分析</span>
                                    </button>
                                  )}
                                  {canShowPrimaryAction ? (
                                    <button
                                      disabled={busy}
                                      type="button"
                                      onClick={() => handlePrimaryAction(group)}
                                    >
                                      <RefreshCw size={14} />
                                      <span>{purchaseWorkbenchActionLabel(primaryAction)}</span>
                                    </button>
                                  ) : null}
                                </div>
                                {isGroupExpanded(group.id) ? (
                                  <div className="purchase-workbench-detail-table-wrap">
                                    {isPendingSplitGroup && activeSplitGroupId !== group.id ? (
                                      <PurchaseWorkbenchSplitGroupDetailTree group={group} />
                                    ) : (
                                      <PurchaseWorkbenchGroupDetailContent
                                        busy={busy}
                                        group={group}
                                        relatedGroups={relatedGroups}
                                        receiveSites={receiveSites}
                                        showSplitPanel={activeSplitGroupId === group.id}
                                        onOpenQuote={onOpenQuote}
                                        onPublishSplit={onPublishSplit}
                                      />
                                    )}
                                  </div>
                                ) : null}
                              </div>
                            );
                          })}
                        </div>
                        ) : (
                          <PurchaseWorkbenchOrderSupplierStatus
                            busy={busy}
                            order={order}
                            todoOnly={todoOnly}
                            onFollowup={(group) => onAction(group, "followup")}
                            onReportException={(group) => onAction(group, "exception")}
                            onOpenQuote={onOpenQuote}
                          />
                        )
                      ) : null}
                    </section>
                    );
                  })}
                </div>
              ) : null}
            </section>
          ))}
        </div>
      ) : null}
      {synced && !loading && snapshot.groupCount === 0 ? (
        <div className="buyer-workbench-empty">当前还没有可展示的采购订单、任务或报价。</div>
      ) : null}
    </section>
  );
}

function BuyerQuoteNotificationPanel({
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

function BuyerQuoteDetailDialog({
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
                  return (
                    <tr key={`${plainText(row.detailIndex ?? row.materialName ?? index)}:${index}`}>
                      <td>{plainText(row.detailIndex ?? index + 1)}</td>
                      <td>{plainText(row.materialName ?? detail.materialName ?? detail.partName)}</td>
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

function taskDetails(task: BuyerProcurementTask): Record<string, unknown>[] {
  return Array.isArray(task.details)
    ? task.details.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

function normalizeBuyerReceiveSiteOption(
  option: BuyerReceiveSiteOption,
  index: number,
): BuyerTaskReceiveSiteOption | null {
  const receiveSiteName = plainText(option.receiveSiteName, "").trim();
  if (!receiveSiteName) {
    return null;
  }
  const receiveSiteId = option.receiveSiteId ?? receiveSiteName;
  const value = String(receiveSiteId ?? receiveSiteName ?? index);
  const receiveSiteType = option.receiveSiteType ?? null;
  const receiveAddressSnapshot = option.receiveAddressSnapshot?.trim() || receiveSiteName;
  const siteCode = option.siteCode?.trim() || null;
  const siteTypeLabel = option.siteTypeLabel?.trim() || null;
  const aliases = [value, receiveSiteName, receiveAddressSnapshot, siteCode, receiveSiteType]
    .filter((item): item is string => Boolean(item))
    .map((item) => item.toLowerCase());
  return {
    receiveSiteId,
    receiveSiteName,
    receiveSiteType,
    receiveAddressSnapshot,
    siteCode,
    siteTypeLabel,
    value,
    label: siteTypeLabel ? `${receiveSiteName} (${siteTypeLabel})` : receiveSiteName,
    aliases,
  };
}

function normalizeBuyerReceiveSiteOptions(options: BuyerReceiveSiteOption[]): BuyerTaskReceiveSiteOption[] {
  const sites: BuyerTaskReceiveSiteOption[] = [];
  const seen = new Set<string>();
  for (const [index, option] of options.entries()) {
    const site = normalizeBuyerReceiveSiteOption(option, index);
    if (!site || seen.has(site.value)) {
      continue;
    }
    seen.add(site.value);
    sites.push(site);
  }
  return sites.length > 0 ? sites : BUYER_RECEIVE_SITE_FALLBACKS;
}

function selectedReceiveSite(value: string, receiveSites: BuyerTaskReceiveSiteOption[]) {
  return (
    receiveSites.find((site) => site.value === value) ??
    defaultBuyerReceiveSite(receiveSites) ??
    BUYER_RECEIVE_SITE_FALLBACKS[0]
  );
}

function normalizeRegion(value: unknown) {
  return typeof value === "string" ? value.trim().toLowerCase() : "";
}

function buyerReceiveSiteMatchesDefault(site: {
  value?: string | null;
  label?: string | null;
  receiveSiteName?: string | null;
  receiveAddressSnapshot?: string | null;
  aliases?: string[];
}) {
  const text = [
    site.value,
    site.label,
    site.receiveSiteName,
    site.receiveAddressSnapshot,
    ...(site.aliases ?? []),
  ]
    .map((item) => normalizeRegion(item))
    .filter(Boolean)
    .join(" ");
  return DEFAULT_BUYER_RECEIVE_SITE_KEYWORDS.some((keyword) => text.includes(keyword));
}

function defaultBuyerReceiveSite(receiveSites: BuyerTaskReceiveSiteOption[]) {
  return receiveSites.find(buyerReceiveSiteMatchesDefault) ?? receiveSites[0];
}

function defaultReceiveSiteOption(receiveSiteOptions?: ReceiveSiteOption[]) {
  return receiveSiteOptions?.find(buyerReceiveSiteMatchesDefault) ?? receiveSiteOptions?.[0] ?? {};
}

function receiveSiteValueFromGroup(
  group: Record<string, unknown>,
  receiveSites: BuyerTaskReceiveSiteOption[],
): string {
  const receiveSiteId = group.receiveSiteId;
  if (receiveSiteId !== undefined && receiveSiteId !== null && receiveSiteId !== "") {
    const matchedById = receiveSites.find((site) => String(site.receiveSiteId) === String(receiveSiteId));
    if (matchedById) {
      return matchedById.value;
    }
  }
  const source = normalizeRegion(
    group.receiveSiteName ?? group.receiveAddressSnapshot ?? group.region ?? group.area,
  );
  if (source) {
    const matched = receiveSites.find(
      (site) =>
        source.includes(site.value) ||
        source.includes(site.receiveSiteName.toLowerCase()) ||
        source.includes(site.label.toLowerCase()) ||
        site.aliases.some((alias) => source.includes(alias)),
    );
    if (matched) {
      return matched.value;
    }
  }
  return defaultBuyerReceiveSite(receiveSites)?.value ?? BUYER_RECEIVE_SITE_FALLBACKS[0].value;
}

function splitGroupKey(group: Record<string, unknown>, index: number) {
  return String(
    group.groupKey ??
      group.erpGroupKey ??
      group.erpSplitGroupId ??
      group.erpGroupId ??
      group.groupNo ??
      group.groupName ??
      index,
  );
}

function splitGroupName(group: Record<string, unknown>, index: number) {
  return plainText(group.groupName ?? group.name ?? group.groupNo, `拆单分组 ${index + 1}`);
}

function taskSplitGroups(task: BuyerProcurementTask): Record<string, unknown>[] {
  const groups = Array.isArray(task.splitGroups)
    ? task.splitGroups.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
  if (groups.length > 0) {
    return groups;
  }
  return [
    {
      groupKey: "group-1",
      groupName: "默认拆单分组",
      detailIndexes: taskDetails(task).map((_, index) => index),
    },
  ];
}

function splitGroupDetailCount(group: Record<string, unknown>, allDetails: Record<string, unknown>[]) {
  const groupDetails = getRecordArray(group.details);
  if (groupDetails.length > 0) {
    return groupDetails.length;
  }
  return Array.isArray(group.detailIndexes) ? group.detailIndexes.length : allDetails.length;
}

function initialGroupReceiveSites(
  groups: Record<string, unknown>[],
  receiveSites: BuyerTaskReceiveSiteOption[],
) {
  return Object.fromEntries(
    groups.map((group, index) => [splitGroupKey(group, index), receiveSiteValueFromGroup(group, receiveSites)]),
  );
}

function taskGroupEffectiveDetails(group: Record<string, unknown>, allDetails: Record<string, unknown>[]) {
  const indexes = Array.isArray(group.detailIndexes)
    ? group.detailIndexes
    : allDetails.map((_, index) => index);
  const groupDetails = getRecordArray(group.details);
  if (groupDetails.length > 0) {
    return groupDetails;
  }
  return indexes
    .map((value) => {
      const index = Number(value);
      return Number.isInteger(index) && index >= 0 && index < allDetails.length ? allDetails[index] : null;
    })
    .filter((item): item is Record<string, unknown> => Boolean(item));
}

function buyerTaskGroupDetailsWithReceiveSite(
  group: Record<string, unknown>,
  allDetails: Record<string, unknown>[],
  receiveSiteOption: BuyerTaskReceiveSiteOption,
) {
  return taskGroupEffectiveDetails(group, allDetails).map((detail) => ({
    ...detail,
    receiveSiteId: receiveSiteOption.receiveSiteId,
    receiveSiteName: receiveSiteOption.receiveSiteName,
    receiveSiteType: receiveSiteOption.receiveSiteType,
    receiveAddressSnapshot: receiveSiteOption.receiveAddressSnapshot ?? receiveSiteOption.receiveSiteName,
  }));
}

function buildBuyerTaskPublishGroups(
  task: BuyerProcurementTask,
  groupReceiveSites: Record<string, string>,
  receiveSiteOptions: BuyerTaskReceiveSiteOption[],
) {
  const details = taskDetails(task);
  return taskSplitGroups(task).map((group, groupIndex) => {
    const groupKey = splitGroupKey(group, groupIndex);
    const receiveSiteOption = selectedReceiveSite(
      groupReceiveSites[groupKey] ?? receiveSiteValueFromGroup(group, receiveSiteOptions),
      receiveSiteOptions,
    );
    return {
      groupKey: group.groupKey ?? groupKey,
      groupName: group.groupName ?? splitGroupName(group, groupIndex),
      detailIndexes: Array.isArray(group.detailIndexes)
        ? group.detailIndexes
        : details.map((_, index) => index),
      details: buyerTaskGroupDetailsWithReceiveSite(group, details, receiveSiteOption),
      receiveSiteId: receiveSiteOption.receiveSiteId,
      receiveSiteName: receiveSiteOption.receiveSiteName,
      receiveSiteType: receiveSiteOption.receiveSiteType,
      receiveAddressSnapshot: receiveSiteOption.receiveAddressSnapshot ?? receiveSiteOption.receiveSiteName,
      quoteTtlHours: task.quoteTtlHours,
      replyTimeoutMinutes: task.replyTimeoutMinutes,
    };
  });
}

function BuyerProcurementTaskPanel({
  busy,
  receiveSites,
  task,
  onPublish,
}: {
  busy: boolean;
  receiveSites: BuyerTaskReceiveSiteOption[];
  task: BuyerProcurementTask;
  onPublish: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
}) {
  const details = taskDetails(task);
  const groups = taskSplitGroups(task);
  const receiveSiteOptions = receiveSites.length > 0 ? receiveSites : BUYER_RECEIVE_SITE_FALLBACKS;
  const groupSelectionKey = groups
    .map((group, index) => `${splitGroupKey(group, index)}:${plainText(group.receiveSiteName)}`)
    .join("|");
  const receiveSitesKey = receiveSiteOptions.map((site) => site.value).join("|");
  const [groupReceiveSites, setGroupReceiveSites] = useState<Record<string, string>>(
    () => initialGroupReceiveSites(groups, receiveSiteOptions),
  );
  const groupKeys = groups.map((group, index) => splitGroupKey(group, index)).join("|");
  const [expandedGroupKeys, setExpandedGroupKeys] = useState<Record<string, boolean>>(
    () => Object.fromEntries(groups.map((group, index) => [splitGroupKey(group, index), false])),
  );
  const isPublished = task.status === "inquiry_published";
  const canPublish =
    !isPublished &&
    details.length > 0 &&
    groups.length > 0 &&
    receiveSiteOptions.length > 0 &&
    groups.every((group, index) => Boolean(groupReceiveSites[splitGroupKey(group, index)]));

  const publishGroups = groups.map((group, groupIndex) => {
    const groupKey = splitGroupKey(group, groupIndex);
    const receiveSiteOption = selectedReceiveSite(
      groupReceiveSites[groupKey] ?? receiveSiteValueFromGroup(group, receiveSiteOptions),
      receiveSiteOptions,
    );
    return {
      groupKey: group.groupKey ?? groupKey,
      groupName: group.groupName ?? splitGroupName(group, groupIndex),
      detailIndexes: Array.isArray(group.detailIndexes)
        ? group.detailIndexes
        : details.map((_, index) => index),
      details: groupDetailsWithReceiveSite(group, receiveSiteOption),
      receiveSiteId: receiveSiteOption.receiveSiteId,
      receiveSiteName: receiveSiteOption.receiveSiteName,
      receiveSiteType: receiveSiteOption.receiveSiteType,
      receiveAddressSnapshot: receiveSiteOption.receiveAddressSnapshot ?? receiveSiteOption.receiveSiteName,
      quoteTtlHours: task.quoteTtlHours,
      replyTimeoutMinutes: task.replyTimeoutMinutes,
    };
  });

  function selectGroupReceiveSite(groupKey: string, site: string) {
    setGroupReceiveSites((current) => ({ ...current, [groupKey]: site }));
  }

  function toggleGroupExpanded(groupKey: string) {
    setExpandedGroupKeys((current) => ({ ...current, [groupKey]: !(current[groupKey] ?? false) }));
  }

  function groupEffectiveDetails(group: Record<string, unknown>) {
    const indexes = Array.isArray(group.detailIndexes)
      ? group.detailIndexes
      : details.map((_, index) => index);
    const groupDetails = getRecordArray(group.details);
    if (groupDetails.length > 0) {
      return groupDetails;
    }
    return indexes
      .map((value) => {
        const index = Number(value);
        return Number.isInteger(index) && index >= 0 && index < details.length ? details[index] : null;
      })
      .filter((item): item is Record<string, unknown> => Boolean(item));
  }

  function groupDetailsWithReceiveSite(
    group: Record<string, unknown>,
    receiveSiteOption: BuyerTaskReceiveSiteOption,
  ) {
    return groupEffectiveDetails(group).map((detail) => ({
      ...detail,
      receiveSiteId: receiveSiteOption.receiveSiteId,
      receiveSiteName: receiveSiteOption.receiveSiteName,
      receiveSiteType: receiveSiteOption.receiveSiteType,
      receiveAddressSnapshot: receiveSiteOption.receiveAddressSnapshot ?? receiveSiteOption.receiveSiteName,
    }));
  }

  useEffect(() => {
    setGroupReceiveSites((current) => {
      const next: Record<string, string> = {};
      for (const [index, group] of groups.entries()) {
        const key = splitGroupKey(group, index);
        const currentValue = current[key];
        next[key] = receiveSiteOptions.some((site) => site.value === currentValue)
          ? currentValue
          : receiveSiteValueFromGroup(group, receiveSiteOptions);
      }
      return next;
    });
  }, [groupSelectionKey, receiveSitesKey, task.id]);

  useEffect(() => {
    setExpandedGroupKeys((current) => {
      const next: Record<string, boolean> = {};
      for (const [index, group] of groups.entries()) {
        const key = splitGroupKey(group, index);
        next[key] = current[key] ?? false;
      }
      return next;
    });
  }, [groupKeys, task.id]);

  return (
    <section className="buyer-task-card">
      <div className="buyer-task-card-header">
        <div className="buyer-quote-icon">
          <ClipboardList size={17} />
        </div>
        <div>
          <strong>{buyerTaskDisplayLabel(task)}</strong>
          <span>{isPublished ? "询价已发布" : "待确认固定分组与收货地区"}</span>
        </div>
      </div>
      <div className="buyer-task-card-meta">
        <span>{details.length} 条明细</span>
        <span>{groups.length} 个固定分组</span>
        <span>每组选择收货地区</span>
        <span>询价 {task.quoteTtlHours ?? 24} 小时</span>
      </div>
      <div className="buyer-task-group-list">
        {groups.map((group, index) => {
          const key = splitGroupKey(group, index);
          const currentSite = groupReceiveSites[key] ?? receiveSiteValueFromGroup(group, receiveSiteOptions);
          const name = splitGroupName(group, index);
          const groupDetails = groupEffectiveDetails(group);
          const isExpanded = expandedGroupKeys[key] ?? false;
          return (
            <section className="buyer-task-group-row" data-expanded={isExpanded} key={`${key}:${index}`}>
              <div className="buyer-task-group-main">
                <button
                  aria-expanded={isExpanded}
                  className="buyer-task-group-toggle"
                  type="button"
                  onClick={() => toggleGroupExpanded(key)}
                >
                  {isExpanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                  <span className="buyer-task-group-summary">
                    <strong>{name}</strong>
                    <span>{groupDetails.length || splitGroupDetailCount(group, details)} 条明细</span>
                  </span>
                </button>
                <div className="buyer-task-site-toggle" role="radiogroup" aria-label={`${name}收货地区`}>
                  {receiveSiteOptions.map((site) => (
                    <button
                      aria-checked={currentSite === site.value}
                      className="workflow-secondary-button compact"
                      data-active={currentSite === site.value}
                      disabled={isPublished}
                      key={site.value}
                      role="radio"
                      type="button"
                      onClick={() => selectGroupReceiveSite(key, site.value)}
                    >
                      <span>{site.label}</span>
                    </button>
                  ))}
                </div>
              </div>
              {isExpanded ? (
                <div className="workflow-detail-table buyer-task-group-detail-table">
                  <div className="workflow-detail-row" data-header="true">
                    <span>序号</span>
                    <span>名称</span>
                    <span>规格</span>
                    <span>数量</span>
                    <span>备注</span>
                  </div>
                  {groupDetails.map((detail, detailIndex) => (
                    <div
                      className="workflow-detail-row"
                      key={`${key}:${plainText(detail.requestDetailId ?? detail.detailId ?? detail.id ?? detailIndex)}:${detailIndex}`}
                    >
                      <span>{plainText(detail.index ?? detailIndex + 1)}</span>
                      <strong>{plainText(detail.materialName ?? detail.partName ?? detail.name, "未命名物料")}</strong>
                      <span>{plainText(detail.specification ?? detail.spec)}</span>
                      <span>{plainText(detail.quantity ?? detail.remainingQuantity)}</span>
                      <span>{plainText(detail.remark)}</span>
                    </div>
                  ))}
                  {groupDetails.length === 0 ? <div className="workflow-detail-empty">当前分组暂无明细。</div> : null}
                </div>
              ) : null}
            </section>
          );
        })}
      </div>
      <div className="buyer-task-card-actions">
        <button
          className="workflow-primary-button"
          disabled={busy || !canPublish}
          type="button"
          onClick={() => onPublish(task, publishGroups)}
        >
          {busy ? <Loader2 className="spin" size={16} /> : <Send size={16} />}
          <span>{isPublished ? "已发布" : "确认拆单并发布询价"}</span>
        </button>
      </div>
    </section>
  );
}

function CurrentApprovalInboxPanel({
  inbox,
  busy,
  onOpen,
  onRefresh,
}: {
  inbox: NonNullable<ReturnType<typeof currentApprovalInbox>>;
  busy: boolean;
  onOpen: (row: ApprovalTodoRow) => void;
  onRefresh: () => void;
}) {
  return (
    <section className="approval-current-panel">
      <div className="approval-current-header">
        <div>
          <strong>{inbox.label}</strong>
          <span>{inbox.rows.length > 0 ? `待处理 ${inbox.rows.length} / ${inbox.total}` : "当前没有待处理订单"}</span>
        </div>
        <button disabled={busy} title="刷新待办" type="button" onClick={onRefresh}>
          <RefreshCw className={busy ? "spin" : undefined} size={16} />
        </button>
      </div>
      {inbox.rows.length > 0 ? (
        <div className="approval-current-list">
          {inbox.rows.map((row) => (
            <button
              disabled={busy}
              key={`${row.requestId}:${row.taskId ?? ""}`}
              title={row.title || row.requestNo}
              type="button"
              onClick={() => onOpen(row)}
            >
              {row.requestNo}
            </button>
          ))}
        </div>
      ) : null}
    </section>
  );
}

export function SessionConversation({
  sessionId,
  events,
  sessionState,
  defaultOpenPurchaseWorkbench = false,
  todoOnly = false,
  onSessionEventsRefresh,
}: {
  sessionId: string;
  events: StandardEvent[];
  connectionStatus: string;
  sessionState?: Record<string, unknown>;
  defaultOpenPurchaseWorkbench?: boolean;
  todoOnly?: boolean;
  onSessionEventsRefresh?: () => Promise<void> | void;
}) {
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [uploadingFile, setUploadingFile] = useState(false);
  const [designSheetType, setDesignSheetType] = useState<DesignUploadSheetType>("hardware");
  const [pendingAttachments, setPendingAttachments] = useState<AttachmentRef[]>([]);
  const [localMessages, setLocalMessages] = useState<ChatMessage[]>([]);
  const [workflowToast, setWorkflowToast] = useState<WorkflowToast | null>(null);
  const [receiveSiteForms, setReceiveSiteForms] = useState<Record<string, ReceiveSiteAssignment>>({});
  const [supplierForm, setSupplierForm] = useState<SupplierResponseInput | null>(null);
  const [workflowSubmitting, setWorkflowSubmitting] = useState(false);
  const [submittingInteractionKey, setSubmittingInteractionKey] = useState<string | null>(null);
  const [submittedInteractionKeys, setSubmittedInteractionKeys] = useState<Set<string>>(() => new Set());
  const [selectedBuyerQuote, setSelectedBuyerQuote] = useState<BuyerQuoteNotification | null>(null);
  const [locallyPublishedBuyerTaskIds, setLocallyPublishedBuyerTaskIds] = useState<Set<string>>(() => new Set());
  const [locallySubmittedBuyerQuoteIds, setLocallySubmittedBuyerQuoteIds] = useState<Set<string>>(() => new Set());
  const [approvalBootstrapReady, setApprovalBootstrapReady] = useState(false);
  const [supplierResidentState, setSupplierResidentState] = useState<Record<string, unknown> | null>(null);
  const [buyerExceptionOrder, setBuyerExceptionOrder] = useState<ProcurementOrderAssignment | null>(null);
  const [purchaseWorkbenchOpen, setPurchaseWorkbenchOpen] = useState(defaultOpenPurchaseWorkbench);
  const [purchaseWorkbenchOrders, setPurchaseWorkbenchOrders] = useState<ProcurementPurchaseOrder[]>([]);
  const [purchaseWorkbenchLoading, setPurchaseWorkbenchLoading] = useState(false);
  const [purchaseWorkbenchSyncedSessionId, setPurchaseWorkbenchSyncedSessionId] = useState("");
  const [purchaseWorkbenchError, setPurchaseWorkbenchError] = useState("");
  const [buyerExceptionForm, setBuyerExceptionForm] = useState<BuyerExceptionFormState | null>(null);
  const [buyerReceiveSites, setBuyerReceiveSites] = useState<BuyerTaskReceiveSiteOption[]>(
    () => BUYER_RECEIVE_SITE_FALLBACKS,
  );
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const messageStreamRef = useRef<HTMLDivElement | null>(null);
  const refreshingBuyerTaskIdsRef = useRef<Set<string>>(new Set());
  // 组件只维护输入和上传等临时状态；持久化会话状态从状态存储和
  // 后端事件快照读取。
  const settings = useLocalSettings();
  const router = useRouter();
  const addSession = useSessionStore((state) => state.addSession);
  const touchSession = useSessionStore((state) => state.touchSession);
  const setPendingLaunch = useSessionStore((state) => state.setPendingLaunch);
  const takePendingLaunch = useSessionStore((state) => state.takePendingLaunch);
  const pendingLaunch = useSessionStore((state) => state.pendingLaunches[sessionId] ?? null);
  const roleResidentKey = useMemo(
    () =>
      normalizeRoleResidentKey(
        sessionState?.roleResidentKey ??
          sessionState?.roleContextKey ??
          sessionState?.agent_profile ??
          sessionState?.roleResident,
      ),
    [sessionState],
  );
  const routeRoleResidentKey = useMemo(() => {
    if (typeof window === "undefined") {
      return "";
    }
    const params = new URLSearchParams(window.location.search);
    return normalizeRoleResidentKey(params.get("roleResident") ?? params.get("aiRole") ?? params.get("roleKey"));
  }, [sessionId]);
  const routeSupplierOrderId = useMemo(() => {
    if (typeof window === "undefined") {
      return "";
    }
    return new URLSearchParams(window.location.search).get("supplierOrderId")?.trim() ?? "";
  }, [sessionId]);
  const effectiveRoleResidentKey = roleResidentKey || routeRoleResidentKey;
  const effectiveSessionState = useMemo(
    () => (supplierResidentState ? { ...(sessionState ?? {}), ...supplierResidentState } : sessionState),
    [sessionState, supplierResidentState],
  );
  const roleCapabilitySource = useMemo(() => {
    const direct = effectiveSessionState?.roleCapabilities;
    if (direct && typeof direct === "object") {
      return direct as Record<string, unknown>;
    }
    const roleProfile = effectiveSessionState?.roleProfile;
    if (roleProfile && typeof roleProfile === "object") {
      const capabilities = (roleProfile as Record<string, unknown>).capabilities;
      if (capabilities && typeof capabilities === "object") {
        return capabilities as Record<string, unknown>;
      }
    }
    return null;
  }, [effectiveSessionState]);
  const capability = useMemo(
    () => roleCapabilities(effectiveRoleResidentKey, roleCapabilitySource),
    [effectiveRoleResidentKey, roleCapabilitySource],
  );
  const effectiveRoleLabel = useMemo(() => {
    return (
      getString(effectiveSessionState?.roleResidentLabel) ??
      getString(effectiveSessionState?.roleContextLabel) ??
      getString((getRecord(effectiveSessionState?.roleProfile) ?? {}).label) ??
      null
    );
  }, [effectiveSessionState]);
  const roleWorkbench = useMemo(
    () => roleWorkbenchForRole(effectiveRoleResidentKey, capability, effectiveRoleLabel),
    [capability, effectiveRoleLabel, effectiveRoleResidentKey],
  );
  const designUploadEnabled = capability.designUpload;
  const approvalProfile = capability.approvalProfile;
  const approvalBootstrapEnabled = approvalProfile !== null;
  const canShowPurchaseWorkbench = canUsePurchaseWorkbench(
    effectiveRoleResidentKey,
    capability,
    approvalProfile,
  );
  const canShowSupplierOrderPanel = effectiveRoleResidentKey === "supplier";
  const approvalBootstrapRef = useRef("");
  const approvalDetailOpenAfterSeqRef = useRef<number | null>(null);
  const approvalInbox = useMemo(
    () => currentApprovalInbox(effectiveSessionState, approvalProfile),
    [approvalProfile, effectiveSessionState],
  );

  function refreshSessionEventsAfterAction(title: string) {
    return Promise.resolve(onSessionEventsRefresh?.()).catch((error: unknown) => {
      appendLocalAssistantMessage(
        error instanceof Error ? `操作已提交，但页面刷新失败：${error.message}` : "操作已提交，但页面刷新失败。",
        title,
      );
    });
  }

  useEffect(() => {
    let cancelled = false;
    if (!canShowPurchaseWorkbench) {
      setPurchaseWorkbenchOpen(false);
      setPurchaseWorkbenchOrders([]);
      setPurchaseWorkbenchError("");
      setPurchaseWorkbenchLoading(false);
      setPurchaseWorkbenchSyncedSessionId("");
      return () => {
        cancelled = true;
      };
    }
    if (!purchaseWorkbenchOpen) {
      return () => {
        cancelled = true;
      };
    }
    setPurchaseWorkbenchLoading(true);
    setPurchaseWorkbenchError("");
    void listProcurementPurchaseOrders()
      .then((orders) => {
        if (!cancelled) {
          setPurchaseWorkbenchOrders(orders);
          setPurchaseWorkbenchSyncedSessionId(sessionId);
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setPurchaseWorkbenchError(
            error instanceof Error ? `采购订单读取失败：${error.message}` : "采购订单读取失败。",
          );
        }
      })
      .finally(() => {
        if (!cancelled) {
          setPurchaseWorkbenchLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [canShowPurchaseWorkbench, purchaseWorkbenchOpen, sessionId]);

  useEffect(() => {
    if (defaultOpenPurchaseWorkbench && canShowPurchaseWorkbench) {
      setPurchaseWorkbenchOpen(true);
    }
  }, [canShowPurchaseWorkbench, defaultOpenPurchaseWorkbench, sessionId]);

  useEffect(() => {
    let cancelled = false;
    if (!canShowPurchaseWorkbench) {
      setBuyerReceiveSites(BUYER_RECEIVE_SITE_FALLBACKS);
      return () => {
        cancelled = true;
      };
    }
    void listBuyerTaskReceiveSites()
      .then((options) => {
        if (!cancelled) {
          setBuyerReceiveSites(normalizeBuyerReceiveSiteOptions(options));
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setBuyerReceiveSites(BUYER_RECEIVE_SITE_FALLBACKS);
          appendLocalAssistantMessage(
            error instanceof Error ? `ERP 收货点读取失败，暂用本地兜底：${error.message}` : "ERP 收货点读取失败，暂用本地兜底。",
            "拆单收货点",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [canShowPurchaseWorkbench, sessionId]);

  useEffect(() => {
    let cancelled = false;
    if (effectiveRoleResidentKey !== "supplier") {
      setSupplierResidentState(null);
      return () => {
        cancelled = true;
      };
    }
    void ensureSupplierResidentSession()
      .then((session) => {
        if (cancelled) {
          return;
        }
        setSupplierResidentState(session.state);
        addSession({
          sessionId: session.session_id,
          title: session.title ?? "供应商常驻会话",
          roleResidentKey: "supplier",
          conversationKind: "todo",
          updatedAt: sessionSummaryUpdatedAt(session),
        });
        for (const linkedSession of supplierFollowupSessionsFromState(session.state)) {
          addSession({
            ...linkedSession,
            activate: false,
          });
        }
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return;
        }
        setLocalMessages((current) => [
          ...current,
          {
            id: `assistant:supplier-sync:${Date.now()}`,
            role: "assistant",
            content: error instanceof Error ? error.message : "供应商订单同步失败。",
            meta: "供应商常驻会话",
          },
        ]);
      });
    return () => {
      cancelled = true;
    };
  }, [addSession, effectiveRoleResidentKey, sessionId]);

  const messages = useMemo(() => {
    const eventMessages = buildEventMessages(events, settings);
    const visibleEventMessages = buyerExceptionForm?.submitted
      ? eventMessages.filter(
          (message) =>
            !(
              (message.role === "user" && /^异常上报(?:\s|$)/.test(message.content.trim())) ||
              (message.role === "assistant" && message.content.includes("收到异常上报，已反馈"))
            ),
        )
      : eventMessages;
    return compactApprovalMessages([...visibleEventMessages, ...localMessages]);
  }, [buyerExceptionForm?.submitted, events, localMessages, settings]);
  const completedDesignImportKeys = useMemo(
    () => completedDesignImportIdempotencyKeys(events, effectiveSessionState),
    [events, effectiveSessionState],
  );
  const designUploadPreviews = useMemo(
    () => designUploadPreviewMap(events, effectiveSessionState),
    [events, effectiveSessionState],
  );
  const receiveSiteGroups = useMemo(() => latestReceiveSitePrompt(events), [events]);
  const supplierPrompt = useMemo(() => latestSupplierPrompt(events), [events]);
  const supplierOrderSession = useMemo(
    () => getSupplierOrderSession(effectiveSessionState),
    [effectiveSessionState],
  );
  const buyerExceptionOrderForForm = supplierOrderSession ?? buyerExceptionOrder;
  const supplierOrderTimelineItems = useMemo(
    () => prioritizeSupplierOrderItems(
      getSupplierResidentOrderTimelineItems(effectiveSessionState, events),
      routeSupplierOrderId,
    ),
    [effectiveSessionState, events, routeSupplierOrderId],
  );
  const supplierPromptDeliveryDate = useMemo(
    () =>
      supplierPrompt?.deliveryDate ??
      supplierOrderDeliveryDate(supplierOrderSession) ??
      supplierOrderTimelineItems.map((item) => supplierOrderDeliveryDate(item.order)).find(Boolean) ??
      null,
    [supplierOrderSession, supplierOrderTimelineItems, supplierPrompt],
  );
  const buyerQuoteTimelineItems = useMemo(
    () =>
      getBuyerQuoteTimelineItems(effectiveSessionState, events).filter(
        (item) =>
          !locallySubmittedBuyerQuoteIds.has(item.id) &&
          canSubmitBuyerQuoteForCurrentOrders(item.notification, purchaseWorkbenchOrders),
      ),
    [effectiveSessionState, events, locallySubmittedBuyerQuoteIds, purchaseWorkbenchOrders],
  );
  const buyerTaskTimelineItems = useMemo(
    () =>
      getBuyerProcurementTaskTimelineItems(effectiveSessionState).filter(
        (item) => !locallyPublishedBuyerTaskIds.has(item.id),
      ),
    [effectiveSessionState, locallyPublishedBuyerTaskIds],
  );
  const purchaseWorkbenchSnapshot = useMemo(
    () =>
      buildPurchaseWorkbenchSnapshot({
        orders: purchaseWorkbenchOrders,
        quoteItems: buyerQuoteTimelineItems,
        taskItems: buyerTaskTimelineItems,
      }),
    [buyerQuoteTimelineItems, buyerTaskTimelineItems, purchaseWorkbenchOrders],
  );
  const timelineItems = useMemo(
    () =>
      buildTimelineItems(
        messages,
        supplierOrderSession,
        supplierOrderTimelineItems,
        buyerQuoteTimelineItems,
        [],
      ),
    [buyerQuoteTimelineItems, messages, supplierOrderSession, supplierOrderTimelineItems],
  );
  const visibleTimelineItems = useMemo(
    () =>
      todoOnly
        ? timelineItems.filter((item) => item.kind !== "message" || isSilentApprovalDetailMessage(item.message))
        : timelineItems,
    [timelineItems, todoOnly],
  );
  const messagesScrollKey = useMemo(() => {
    const messageKey = messages
      .map(
        (message) =>
          `${message.id}:${message.content.length}:${message.reasoningContent?.length ?? 0}:${
            message.widgets?.length ?? 0
          }:${
            message.streaming ? "1" : "0"
          }`,
      )
      .join("|");
    const orderKey = supplierOrderSession
      ? supplierOrderSession.id
      : supplierOrderTimelineItems.map((item) => `${item.id}:${item.order.status}:${item.seq}`).join("|");
    const buyerQuoteKey = buyerQuoteTimelineItems
      .map((item) => `${item.id}:${item.notification.status ?? ""}:${item.seq}`)
      .join("|");
    const buyerTaskKey = buyerTaskTimelineItems
      .map((item) => `${item.id}:${item.task.status}:${item.seq}`)
      .join("|");
    return `${messageKey}::${orderKey}::${buyerQuoteKey}::${buyerTaskKey}`;
  }, [buyerQuoteTimelineItems, buyerTaskTimelineItems, messages, supplierOrderSession, supplierOrderTimelineItems]);

  function appendLocalAssistantMessage(content: string, meta: string) {
    setLocalMessages((current) => [
      ...current,
      {
        id: `assistant:local:${Date.now()}:${current.length}`,
        role: "assistant",
        content,
        meta,
      },
    ]);
  }

  function showWorkflowToast(title: string, step: string, content: string) {
    setWorkflowToast({
      id: `workflow-toast:${Date.now()}`,
      title,
      step,
      content,
    });
  }

  useEffect(() => {
    if (!workflowToast) {
      return;
    }
    const timer = window.setTimeout(() => {
      setWorkflowToast((current) => (current?.id === workflowToast.id ? null : current));
    }, 5200);
    return () => window.clearTimeout(timer);
  }, [workflowToast]);

  function getInteractionState(interaction?: InteractionRequest): InteractionState | undefined {
    if (!interaction) {
      return undefined;
    }
    const key = interactionIdentity(interaction);
    const designImportKey = designImportInteractionIdempotencyKey(interaction);
    return {
      submitting: submittingInteractionKey === key,
      submitted:
        submittedInteractionKeys.has(key) ||
        Boolean(designImportKey && completedDesignImportKeys.has(designImportKey)),
    };
  }

  function queuePreparedMessage(
    messageContent: string,
    attachments: AttachmentRef[] = [],
    displayContent?: string,
  ) {
    const cleanContent = messageContent.trim();
    if (!cleanContent) {
      return;
    }
    setBusy(true);
    void sendMessage(sessionId, cleanContent, attachments, displayContent)
      .then(() => {
        setPendingAttachments([]);
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error
            ? error.message
            : settings.language === "en-US"
              ? "Send failed"
              : "发送失败",
          settings.language === "en-US" ? "Send failed" : "发送失败",
        );
      })
      .finally(() => setBusy(false));
  }

  function submitBuyerExceptionReport(messageContent: string, displayContent: string | undefined, anchorMessageId: string) {
    const cleanContent = messageContent.trim();
    if (!cleanContent) {
      return;
    }
    setBusy(true);
    void sendMessage(sessionId, cleanContent, [], displayContent)
      .then((response) => {
        setPendingAttachments([]);
        touchSession(sessionId);
        const accepted = response.decision === "procurement.action.followup_status";
        if (!accepted) {
          setBuyerExceptionForm((current) =>
            current && current.anchorMessageId === anchorMessageId
              ? { ...current, submitted: false }
              : current,
          );
        }
        appendLocalAssistantMessage(
          response.assistant_message?.trim() || "收到异常上报，已反馈。",
          "异常上报",
        );
      })
      .catch((error: unknown) => {
        setBuyerExceptionForm((current) =>
          current && current.anchorMessageId === anchorMessageId
            ? { ...current, submitted: false }
            : current,
        );
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "异常上报提交失败，请稍后重试。",
          "异常上报",
        );
      })
      .finally(() => setBusy(false));
  }

  function isBuyerExceptionFormLaunch(launch: PendingSessionLaunch) {
    const displayContent = launch.displayContent?.trim() || launch.content.trim();
    return (
      Boolean(supplierOrderSession ?? launch.supplierOrder) &&
      BUYER_WORKBENCH_ROLE_KEYS.has(effectiveRoleResidentKey) &&
      (launch.openExceptionForm === true || /^异常上报(?:\s|$)/.test(displayContent))
    );
  }

  function handlePendingLaunch(launch: PendingSessionLaunch) {
    const launchOrder = supplierOrderSession ?? launch.supplierOrder;
    if (isBuyerExceptionFormLaunch(launch) && launchOrder) {
      const displayContent = launch.displayContent?.trim() || launch.content.trim() || "异常上报";
      const now = Date.now();
      const assistantMessageId = `assistant:exception-form:${sessionId}:${launchOrder.id}:${now}`;
      setLocalMessages((current) => [
        ...current,
        {
          id: `user:exception-launch:${sessionId}:${now}`,
          role: "user",
          content: displayContent,
          meta: "你",
        },
        {
          id: assistantMessageId,
          role: "assistant",
          content: "请填写异常上报表单，确认后我会提交到采购跟单异常流程。",
          meta: "异常上报",
        },
      ]);
      setBuyerExceptionOrder(launchOrder);
      setBuyerExceptionForm({
        orderId: launchOrder.id,
        anchorMessageId: assistantMessageId,
        submitted: false,
      });
      return;
    }
    if (launch.openExceptionForm || /^异常上报(?:\s|$)/.test(launch.displayContent?.trim() || launch.content.trim())) {
      return;
    }
    queuePreparedMessage(launch.content, launch.attachments ?? [], launch.displayContent);
  }

  function refreshPurchaseWorkbench() {
    if (!canShowPurchaseWorkbench) {
      return;
    }
    setPurchaseWorkbenchLoading(true);
    setPurchaseWorkbenchError("");
    void listProcurementPurchaseOrders()
      .then((orders) => {
        setPurchaseWorkbenchOrders(orders);
        setPurchaseWorkbenchSyncedSessionId(sessionId);
      })
      .catch((error: unknown) => {
        setPurchaseWorkbenchError(
          error instanceof Error ? `采购订单读取失败：${error.message}` : "采购订单读取失败。",
        );
      })
      .finally(() => setPurchaseWorkbenchLoading(false));
  }

  async function openPurchaseWorkbenchChat(group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) {
    if (workflowSubmitting) {
      return;
    }
    const actionLabel = purchaseWorkbenchActionLabel(action);
    const title = `采购${actionLabel} ${group.orderLabel}`;
    const content = purchaseWorkbenchLaunchContent(group, action);
    const displayContent = purchaseWorkbenchLaunchDisplayContent(group, action);
    setWorkflowSubmitting(true);
    try {
      const boundOrderSupplierId = action === "followup" || action === "exception" ? group.orderSupplierIds?.[0] : null;
      if (boundOrderSupplierId) {
        const session = await ensureBuyerSupplierOrderSession(boundOrderSupplierId);
        addSession({
          sessionId: session.session_id,
          title: session.title ?? title,
          roleResidentKey: (getString(session.state.roleResidentKey) ?? effectiveRoleResidentKey) || "purchase_user",
          conversationKind: "supplier_order",
          updatedAt: sessionSummaryUpdatedAt(session),
        });
        setPendingLaunch(
          session.session_id,
          action === "exception"
            ? {
                content: displayContent ?? "异常上报",
                displayContent,
                openExceptionForm: true,
                supplierOrder: getSupplierOrderSession(session.state) ?? undefined,
              }
            : { content, displayContent },
        );
        router.push(withEmbeddedErpParams(`/session/${session.session_id}`));
        return;
      }
      const session = await createSession(
        title,
        effectiveRoleResidentKey
          ? {
              roleContextKey: effectiveRoleResidentKey,
              roleContextLabel: effectiveRoleLabel,
              roleContextTitle: effectiveRoleLabel ? `${effectiveRoleLabel}工作台会话` : "采购工作台会话",
            }
          : {},
      );
      addSession({
        sessionId: session.session_id,
        title: session.title ?? title,
        roleResidentKey: effectiveRoleResidentKey || undefined,
        conversationKind: "chat",
        updatedAt: sessionSummaryUpdatedAt(session),
      });
      setPendingLaunch(session.session_id, { content, displayContent });
      router.push(withEmbeddedErpParams(`/session/${session.session_id}`));
    } catch (error) {
      appendLocalAssistantMessage(
        error instanceof Error ? error.message : "采购工作台会话创建失败。",
        "采购工作台",
      );
    } finally {
      setWorkflowSubmitting(false);
    }
  }

  useEffect(() => {
    if (pendingLaunch) {
      if (
        (pendingLaunch.openExceptionForm ||
          /^异常上报(?:\s|$)/.test(pendingLaunch.displayContent?.trim() || pendingLaunch.content.trim())) &&
        !supplierOrderSession &&
        !pendingLaunch.supplierOrder
      ) {
        return;
      }
      const launch = takePendingLaunch(sessionId);
      if (launch) {
        handlePendingLaunch(launch);
      }
    }
  }, [pendingLaunch, sessionId, supplierOrderSession, takePendingLaunch]);

  useEffect(() => {
    setApprovalBootstrapReady(!approvalBootstrapEnabled);
  }, [approvalBootstrapEnabled, effectiveRoleResidentKey, sessionId]);

  useEffect(() => {
    setLocallyPublishedBuyerTaskIds(new Set());
    if (!pendingLaunch) {
      setBuyerExceptionForm(null);
      setBuyerExceptionOrder(null);
    }
  }, [sessionId]);

  useEffect(() => {
    if (!approvalBootstrapEnabled || !effectiveRoleResidentKey) {
      return;
    }
    const bootstrapKey = `${sessionId}:${effectiveRoleResidentKey}`;
    if (approvalBootstrapRef.current === bootstrapKey) {
      return;
    }
    approvalBootstrapRef.current = bootstrapKey;
    setWorkflowSubmitting(true);
    void bootstrapProcurementApproval(sessionId)
      .then(() => {
        setApprovalBootstrapReady(true);
        return refreshSessionEventsAfterAction("审批待办");
      })
      .catch((error: unknown) => {
        setApprovalBootstrapReady(true);
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "主管审批待办读取失败",
          "审批待办",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }, [approvalBootstrapEnabled, effectiveRoleResidentKey, onSessionEventsRefresh, sessionId]);

  useEffect(() => {
    const stream = messageStreamRef.current;
    if (!stream) {
      return;
    }
    const frame = window.requestAnimationFrame(() => {
      const distanceFromBottom = stream.scrollHeight - stream.scrollTop - stream.clientHeight;
      if (distanceFromBottom < 180) {
        stream.scrollTop = stream.scrollHeight;
      }
    });
    return () => window.cancelAnimationFrame(frame);
  }, [messagesScrollKey, sessionId]);

  useEffect(() => {
    if (receiveSiteGroups.length === 0) {
      setReceiveSiteForms({});
      return;
    }
    const next: Record<string, ReceiveSiteAssignment> = {};
    for (const group of receiveSiteGroups) {
      const site = group.currentReceiveSite ?? defaultReceiveSiteOption(group.receiveSiteOptions);
      next[group.targetGroupKey] = {
        targetGroupKey: group.targetGroupKey,
        receiveSiteId: site.receiveSiteId ?? null,
        receiveSiteName: site.receiveSiteName ?? "",
        receiveSiteType: site.receiveSiteType ?? "",
        receiveAddressSnapshot: site.receiveAddressSnapshot ?? "",
      };
    }
    setReceiveSiteForms(next);
  }, [receiveSiteGroups]);

  useEffect(() => {
    if (!supplierPrompt) {
      setSupplierForm(null);
      return;
    }
    const supplier = supplierPrompt.currentSupplier ?? {};
    const requiresPrice = supplierPrompt.requiresPrice !== false;
    setSupplierForm({
      groupId: supplierPrompt.groupId,
      supplierId: supplier.supplierId ?? null,
      supplierName: supplier.supplierName ?? "",
      accepted: true,
      finalConfirmedPrice:
        supplierPrompt.finalConfirmedPrice ?? supplierPrompt.suggestedPrice ?? getNumberLike(supplier.suggestedPrice),
      remark: "",
    });
  }, [supplierPrompt]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();
    if (!content || busy || uploadingFile) {
      return;
    }
    setDraft("");
    if (
      supplierOrderSession &&
      BUYER_WORKBENCH_ROLE_KEYS.has(effectiveRoleResidentKey) &&
      content.includes("异常上报") &&
      !content.includes("采购跟单payload：")
    ) {
      setPendingAttachments([]);
      const assistantMessageId = `assistant:exception-form:${sessionId}:${supplierOrderSession.id}:${Date.now()}`;
      setLocalMessages((current) => [
        ...current,
        {
          id: assistantMessageId,
          role: "assistant",
          content: "已打开异常上报表单，请填写异常事实、影响范围和期望处理后提交。",
          meta: "异常上报",
        },
      ]);
      setBuyerExceptionForm({
        orderId: supplierOrderSession.id,
        anchorMessageId: assistantMessageId,
        submitted: false,
      });
      return;
    }
    queuePreparedMessage(content, pendingAttachments);
  }

  function renderBuyerExceptionFormAfter(message: ChatMessage) {
    if (
      !buyerExceptionOrderForForm ||
      !buyerExceptionForm ||
      buyerExceptionForm.orderId !== buyerExceptionOrderForForm.id ||
      buyerExceptionForm.anchorMessageId !== message.id ||
      !BUYER_WORKBENCH_ROLE_KEYS.has(effectiveRoleResidentKey)
    ) {
      return null;
    }
    return (
      <section className="message-row workflow-message-row" data-role="assistant">
        <div className="message-avatar" data-role="assistant">
          <Bot size={17} />
        </div>
        <div className="message-bubble workflow-message-bubble" data-role="assistant">
          <BuyerFollowupExceptionForm
            busy={busy}
            order={buyerExceptionOrderForForm}
            submitted={buyerExceptionForm.submitted}
            onSubmit={(content, displayContent) => {
              setBuyerExceptionForm((current) =>
                current && current.anchorMessageId === message.id
                  ? { ...current, submitted: true }
                  : current,
              );
              submitBuyerExceptionReport(content, displayContent, message.id);
            }}
          />
        </div>
      </section>
    );
  }

  function handleAttachClick() {
    fileInputRef.current?.click();
  }

  function handleRemoveAttachment(index: number) {
    setPendingAttachments((current) => current.filter((_, itemIndex) => itemIndex !== index));
  }

  async function uploadDesignSheet(file: File) {
    try {
      await parseProcurementDesignUpload(sessionId, file, designSheetType);
      touchSession(sessionId);
      return;
    } catch (error) {
      if (!isMissingSessionError(error)) {
        throw error;
      }
    }

    const resident = await ensureRoleResidentSession("design_user");
    addSession({
      sessionId: resident.session_id,
      title: resident.title ?? "设计人员常驻会话",
      roleResidentKey: "design_user",
      conversationKind: "todo",
      updatedAt: sessionSummaryUpdatedAt(resident),
    });
    await parseProcurementDesignUpload(resident.session_id, file, designSheetType);
    touchSession(resident.session_id);
    router.replace(replaceSessionIdInCurrentUrl(resident.session_id));
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || !designUploadEnabled) {
      return;
    }
    setUploadingFile(true);
    void uploadDesignSheet(file)
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error
            ? error.message
            : settings.language === "en-US"
              ? "Design upload failed"
              : "设计上传失败",
          settings.language === "en-US" ? "Design upload failed" : "设计上传失败",
        );
      })
      .finally(() => setUploadingFile(false));
  }

  function handleComposerKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) {
      return;
    }
    event.preventDefault();
    event.currentTarget.form?.requestSubmit();
  }

  function updateReceiveSite(groupKey: string, patch: Partial<ReceiveSiteAssignment>) {
    setReceiveSiteForms((current) => ({
      ...current,
      [groupKey]: {
        ...(current[groupKey] ?? { targetGroupKey: groupKey }),
        ...patch,
      },
    }));
  }

  function handleReceiveSiteOption(group: ReceiveSiteGroup, optionIndex: number) {
    const option = group.receiveSiteOptions?.[optionIndex];
    if (!option) {
      return;
    }
    updateReceiveSite(group.targetGroupKey, {
      receiveSiteId: option.receiveSiteId ?? null,
      receiveSiteName: option.receiveSiteName ?? "",
      receiveSiteType: option.receiveSiteType ?? "",
      receiveAddressSnapshot: option.receiveAddressSnapshot ?? "",
    });
  }

  function handleReceiveSiteSubmit() {
    const missingGroups = receiveSiteGroups.filter((group) => {
      const assignment = receiveSiteForms[group.targetGroupKey];
      return !assignment?.receiveSiteName;
    });
    if (missingGroups.length > 0) {
      appendLocalAssistantMessage("请为当前显示的拆单分组选择收货点。", "收货点选择");
      return;
    }
    const visibleGroupKeys = new Set(receiveSiteGroups.map((group) => group.targetGroupKey));
    const assignments = Object.values(receiveSiteForms).filter(
      (assignment) => assignment.targetGroupKey && visibleGroupKeys.has(assignment.targetGroupKey),
    );
    setWorkflowSubmitting(true);
    void submitProcurementReceiveSites(sessionId, assignments)
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "收货点提交失败",
          "收货点提交失败",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  function updateSupplierForm(patch: Partial<SupplierResponseInput>) {
    setSupplierForm((current) => (current ? { ...current, ...patch } : current));
  }

  function submitSupplierResponse(accepted: boolean) {
    if (!supplierForm) {
      return;
    }
    const payload: SupplierResponseInput = { ...supplierForm, accepted };
    const requiresPrice = supplierPrompt?.requiresPrice !== false;
    if (accepted && requiresPrice && !payload.finalConfirmedPrice) {
      appendLocalAssistantMessage("请填写供应商最终报价。", "供应商确认");
      return;
    }
    setWorkflowSubmitting(true);
    void submitProcurementSupplierResponse(sessionId, payload)
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "供应商回复提交失败",
          "供应商回复提交失败",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  function refreshApprovalInbox() {
    if (!approvalBootstrapEnabled) {
      return;
    }
    setWorkflowSubmitting(true);
    void bootstrapProcurementApproval(sessionId)
      .then(() => {
        touchSession(sessionId);
        return refreshSessionEventsAfterAction("审批待办");
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "审批待办刷新失败",
          "审批待办",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  function openApprovalTodo(row: ApprovalTodoRow) {
    approvalDetailOpenAfterSeqRef.current = events.reduce((maxSeq, event) => Math.max(maxSeq, event.seq), 0);
    setWorkflowSubmitting(true);
    void openProcurementApprovalDetail(sessionId, approvalOpenPayload(row))
      .then(() => {
        touchSession(sessionId);
        return refreshSessionEventsAfterAction("审批待办");
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "审批详情打开失败",
          "审批待办",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  function handleInteractionSubmit(submission: InteractionSubmission) {
    const actionType = submission.interaction.actionType ?? submission.interaction.id ?? "unknown";
    const interactionKey = interactionIdentity(submission.interaction);
    const currentState = getInteractionState(submission.interaction);
    if (currentState?.submitted || currentState?.submitting) {
      return;
    }
    const values = {
      ...(submission.interaction.values ?? {}),
      ...(submission.values ?? {}),
      ...interactionValuePayload(submission.value),
    };
    setWorkflowSubmitting(true);
    setSubmittingInteractionKey(interactionKey);
    const request =
      actionType === "procurement.design_import.confirm"
        ? confirmProcurementDesignImport(sessionId, values)
        : actionType === "procurement.approval.detail.open"
          ? openProcurementApprovalDetail(sessionId, values)
          : actionType === "procurement.approval.action"
            ? submitProcurementApprovalAction(sessionId, values)
            : null;
    if (!request) {
      appendLocalAssistantMessage(`暂不支持的交互动作：${actionType}`, "交互卡");
      setSubmittingInteractionKey(null);
      setWorkflowSubmitting(false);
      return;
    }
    if (actionType === "procurement.approval.detail.open") {
      approvalDetailOpenAfterSeqRef.current = events.reduce((maxSeq, event) => Math.max(maxSeq, event.seq), 0);
    }
    void request
      .then(() => {
        if (actionType !== "procurement.approval.detail.open") {
          setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
        }
        if (actionType === "procurement.approval.detail.open") {
          touchSession(sessionId);
          return refreshSessionEventsAfterAction("审批待办");
        }
        if (actionType === "procurement.approval.action") {
          touchSession(sessionId);
        }
        return undefined;
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "交互提交失败",
          "交互卡",
        );
      })
      .finally(() => {
        setSubmittingInteractionKey(null);
        setWorkflowSubmitting(false);
      });
  }

  function submitBuyerQuotes(notification: BuyerQuoteNotification) {
    setWorkflowSubmitting(true);
    void submitProcurementQuotesToErp(notification.purchaseOrderId)
      .then((updated) => {
        const nextNotification: BuyerQuoteNotification = {
          ...notification,
          status: updated.status,
          order: updated,
        };
        setLocallySubmittedBuyerQuoteIds((current) => new Set(current).add(notification.id));
        setSelectedBuyerQuote(null);
        appendLocalAssistantMessage(
          updated.status === "awaiting_supplier_acceptance" || updated.businessStage === "purchase"
            ? `已截单比价并生成采购订单，等待供应商接单：${notification.orderNo ?? updated.orderNo ?? notification.purchaseOrderId}。`
            : `已截单并提交 ERP 比价：${notification.orderNo ?? updated.orderNo ?? notification.purchaseOrderId}。`,
          "采购截单",
        );
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "截单比价失败",
          "采购截单",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  function refreshBuyerTaskSplitDetail(task: BuyerProcurementTask) {
    if (!shouldRefreshBuyerTaskSplitDetail(task) || refreshingBuyerTaskIdsRef.current.has(task.id)) {
      return;
    }
    refreshingBuyerTaskIdsRef.current.add(task.id);
    void refreshBuyerProcurementTaskSplitDetail(task.id)
      .then(() => {
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "刷新 ERP 拆单分组失败",
          "采购拆单",
        );
      })
      .finally(() => {
        refreshingBuyerTaskIdsRef.current.delete(task.id);
      });
  }

  function publishBuyerTaskInquiry(task: BuyerProcurementTask, groups: Record<string, unknown>[]) {
    setWorkflowSubmitting(true);
    void publishBuyerProcurementTaskInquiry(task.id, {
      groups,
      quoteTtlHours: task.quoteTtlHours,
      replyTimeoutMinutes: task.replyTimeoutMinutes,
    })
      .then((result) => {
        const feedback = buyerTaskPublishMessage(task, result);
        const nextStep = buyerTaskPublishStep(result);
        setLocallyPublishedBuyerTaskIds((current) => new Set(current).add(task.id));
        appendLocalAssistantMessage(feedback, "采购分流");
        showWorkflowToast("拆单已提交", nextStep, feedback);
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "发布询价失败",
          "采购询价",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  return (
    <section className={todoOnly ? "chat-window todo-only" : "chat-window"}>
      {workflowToast ? (
        <div aria-live="polite" className="procurement-toast" role="status">
          <span className="procurement-toast-icon">
            <Check size={16} />
          </span>
          <div>
            <strong>{workflowToast.title}</strong>
            <span className="procurement-toast-step">{workflowToast.step}</span>
            <span>{workflowToast.content}</span>
          </div>
        </div>
      ) : null}
      <div className="message-stream" ref={messageStreamRef}>
        {effectiveRoleResidentKey ? (
          <section className="role-session-context" data-layout={roleWorkbench.layout}>
            <div>
              <strong>{roleWorkbench.title}</strong>
              <span>{roleWorkbench.summary}</span>
            </div>
            {canShowPurchaseWorkbench ? (
              <button
                aria-expanded={purchaseWorkbenchOpen}
                className="role-session-action-button"
                data-active={purchaseWorkbenchOpen}
                disabled={workflowSubmitting}
                title={purchaseWorkbenchOpen ? "收起采购工作台" : "打开采购工作台"}
                type="button"
                onClick={() => setPurchaseWorkbenchOpen((current) => !current)}
              >
                <ClipboardList size={16} />
                <span>采购工作台</span>
              </button>
            ) : roleWorkbench.featureLabels.length > 0 ? (
              <div className="role-workspace-features compact" data-layout={roleWorkbench.layout}>
                {roleWorkbench.featureLabels.map((label) => (
                  <span key={label}>{label}</span>
                ))}
              </div>
            ) : null}
          </section>
        ) : null}
        {purchaseWorkbenchOpen && canShowPurchaseWorkbench ? (
          <PurchaseWorkbenchPanel
            busy={workflowSubmitting}
            error={purchaseWorkbenchError}
            loading={purchaseWorkbenchLoading}
            orders={purchaseWorkbenchOrders}
            receiveSites={buyerReceiveSites}
            snapshot={purchaseWorkbenchSnapshot}
            synced={purchaseWorkbenchSyncedSessionId === sessionId}
            todoOnly={todoOnly}
            onAction={openPurchaseWorkbenchChat}
            onOpenQuote={setSelectedBuyerQuote}
            onPublishSplit={publishBuyerTaskInquiry}
            onRefresh={refreshPurchaseWorkbench}
          />
        ) : null}
        {approvalInbox && approvalBootstrapReady ? (
          <CurrentApprovalInboxPanel
            busy={workflowSubmitting}
            inbox={approvalInbox}
            onOpen={openApprovalTodo}
            onRefresh={refreshApprovalInbox}
          />
        ) : null}
        {visibleTimelineItems.map((item) =>
          item.kind === "message" && isSilentApprovalDetailMessage(item.message) ? (
            <AiRichMessage
              content={item.message.content}
              interaction={item.message.interaction}
              interactionState={getInteractionState(item.message.interaction)}
              autoOpenApprovalDialog={
                approvalDetailOpenAfterSeqRef.current !== null &&
                (item.message.seq ?? 0) > approvalDetailOpenAfterSeqRef.current
              }
              key={item.key}
              meta={item.message.meta}
              metrics={item.message.metrics}
              reasoningContent={item.message.reasoningContent}
              role={item.message.role}
              streaming={item.message.streaming}
              uiActions={item.message.uiActions}
              widgets={item.message.widgets}
              onInteractionSubmit={handleInteractionSubmit}
            />
          ) : item.kind === "message" ? (
            <Fragment key={item.key}>
              <article className="message-row" data-role={item.message.role}>
                <div className="message-avatar" data-role={item.message.role}>
                  {item.message.role === "assistant" ? <Bot size={17} /> : <UserRound size={17} />}
                </div>
                <div className="message-bubble" data-role={item.message.role}>
                  {(() => {
                    const designPreview = designUploadPreviewForMessage(item.message, designUploadPreviews);
                    return (
                      <AiRichMessage
                        content={item.message.content}
                        interaction={item.message.interaction}
                        interactionState={getInteractionState(item.message.interaction)}
                        autoOpenApprovalDialog={
                          approvalDetailOpenAfterSeqRef.current !== null &&
                          (item.message.seq ?? 0) > approvalDetailOpenAfterSeqRef.current
                        }
                        beforeInteraction={
                          designPreview ? <DesignUploadFilePreview preview={designPreview} /> : undefined
                        }
                        meta={item.message.meta}
                        metrics={item.message.metrics}
                        reasoningContent={item.message.reasoningContent}
                        role={item.message.role}
                        streaming={item.message.streaming}
                        uiActions={item.message.uiActions}
                        widgets={item.message.widgets}
                        onInteractionSubmit={handleInteractionSubmit}
                      />
                    );
                  })()}
                </div>
              </article>
              {renderBuyerExceptionFormAfter(item.message)}
            </Fragment>
          ) : item.kind === "supplier-order" ? (
            canShowSupplierOrderPanel ? (
              <article className="message-row workflow-message-row" data-role="assistant" key={item.key}>
                <div className="message-avatar" data-role="assistant">
                  <Bot size={17} />
                </div>
                <div className="message-bubble workflow-message-bubble" data-role="assistant">
                  <SupplierOrderSessionPanel assignment={item.order} />
                </div>
              </article>
            ) : null
          ) : item.kind === "buyer-quote" ? (
            <BuyerQuoteNotificationPanel
              key={item.key}
              notification={item.notification}
              onOpen={setSelectedBuyerQuote}
            />
          ) : (
            <BuyerProcurementTaskPanel
              busy={workflowSubmitting}
              key={item.key}
              receiveSites={buyerReceiveSites}
              task={item.task}
              onPublish={publishBuyerTaskInquiry}
            />
          ),
        )}
        {receiveSiteGroups.length > 0 ? (
          <section className="workflow-action-panel">
            <div className="workflow-action-heading">
              <div>
                <strong>选择收货点</strong>
                <span>采购流程已暂停，请为每个拆单分组指定收货点。</span>
              </div>
            </div>
            <div className="workflow-field-list">
              {receiveSiteGroups.map((group) => {
                const form = receiveSiteForms[group.targetGroupKey] ?? {
                  targetGroupKey: group.targetGroupKey,
                };
                return (
                  <div className="workflow-field-card" key={group.targetGroupKey}>
                    <div className="workflow-field-title">
                      <strong>{group.groupName ?? group.targetGroupKey}</strong>
                      <span>{group.itemCount ?? 0} 条明细</span>
                    </div>
                    <select
                      disabled={!group.receiveSiteOptions || group.receiveSiteOptions.length === 0}
                      value={Math.max(
                        0,
                        group.receiveSiteOptions?.findIndex(
                          (option) =>
                            String(option.receiveSiteId ?? option.receiveSiteName ?? "") ===
                            String(form.receiveSiteId ?? form.receiveSiteName ?? ""),
                        ) ?? 0,
                      )}
                      onChange={(event) => handleReceiveSiteOption(group, Number(event.target.value))}
                    >
                      {group.receiveSiteOptions && group.receiveSiteOptions.length > 0 ? (
                        group.receiveSiteOptions.map((option, index) => (
                          <option key={`${group.targetGroupKey}:${index}`} value={index}>
                            {option.receiveSiteName ?? `收货点 ${index + 1}`}
                          </option>
                        ))
                      ) : (
                        <option value={0}>暂无可选收货点</option>
                      )}
                    </select>
                  </div>
                );
              })}
            </div>
            <button
              className="workflow-primary-button"
              disabled={workflowSubmitting}
              type="button"
              onClick={handleReceiveSiteSubmit}
            >
              {workflowSubmitting ? <Loader2 className="spin" size={16} /> : <Check size={16} />}
              <span>提交收货点并继续</span>
            </button>
          </section>
        ) : null}

        {supplierPrompt && supplierForm ? (
          <section className="workflow-action-panel">
          <div className="workflow-action-heading">
            <div>
              <strong>供应商询单</strong>
              <span>{supplierPrompt.message ?? "请发送组内明细并确认供应商是否接单。"}</span>
            </div>
          </div>
          <div className="workflow-supplier-summary">
            <strong>{supplierForm.supplierName || supplierForm.supplierId || "当前候选供应商"}</strong>
            <span>
              {supplierPrompt.groupName ? `${supplierPrompt.groupName} · ` : ""}
              {supplierPrompt.groupDetails?.length ?? 0} 条明细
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
            {(supplierPrompt.groupDetails ?? []).length > 0 ? (
              (supplierPrompt.groupDetails ?? []).map((detail, index) => (
                <div
                  className="workflow-detail-row"
                  key={`${detail.detailId ?? detail.materialName ?? "detail"}:${index}`}
                >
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
              value={supplierForm.supplierId ?? ""}
              onChange={(event) => updateSupplierForm({ supplierId: Number(event.target.value) || null })}
            />
            <input
              placeholder="供应商名称"
              value={supplierForm.supplierName ?? ""}
              onChange={(event) => updateSupplierForm({ supplierName: event.target.value })}
            />
          </div>
          <div className="workflow-supplier-summary">
            <strong>{supplierPrompt.requiresPrice === false ? "订单交期" : "要求交期"}</strong>
            <span>{supplierPromptDeliveryDate ?? "ERP 未返回"}</span>
          </div>
          {supplierPrompt.requiresPrice === false ? (
            <div className="workflow-supplier-summary">
              <strong>询价单已带价格</strong>
              <span>{supplierForm.finalConfirmedPrice ?? supplierPrompt.finalConfirmedPrice ?? "未返回"}</span>
            </div>
          ) : (
            <div className="workflow-inline-fields single">
              <input
                placeholder="最终价格"
                value={supplierForm.finalConfirmedPrice ?? ""}
                onChange={(event) =>
                  updateSupplierForm({ finalConfirmedPrice: Number(event.target.value) || null })
                }
              />
            </div>
          )}
          <input
            className="workflow-full-input"
            placeholder="备注"
            value={supplierForm.remark ?? ""}
            onChange={(event) => updateSupplierForm({ remark: event.target.value })}
          />
          <div className="workflow-actions">
            <button
              className="workflow-secondary-button"
              disabled={workflowSubmitting}
              type="button"
              onClick={() => submitSupplierResponse(false)}
            >
              <XCircle size={16} />
              <span>拒绝，询问下一家</span>
            </button>
            <button
              className="workflow-primary-button"
              disabled={workflowSubmitting}
              type="button"
              onClick={() => submitSupplierResponse(true)}
            >
              {workflowSubmitting ? <Loader2 className="spin" size={16} /> : <Check size={16} />}
              <span>同意接单并继续</span>
            </button>
          </div>
        </section>
        ) : null}
      </div>

      {todoOnly && localMessages.length > 0 ? (
        <div className="todo-notice-list">
          {localMessages.map((message) => (
            <div className="todo-notice" key={message.id}>
              <strong>{message.meta}</strong>
              <span>{message.content}</span>
            </div>
          ))}
        </div>
      ) : null}

      {selectedBuyerQuote ? (
        <BuyerQuoteDetailDialog
          busy={workflowSubmitting}
          notification={selectedBuyerQuote}
          onClose={() => setSelectedBuyerQuote(null)}
          onSubmitQuotes={submitBuyerQuotes}
        />
      ) : null}

      {todoOnly ? null : (
      <form className="chat-input-bar" onSubmit={handleSubmit}>
        {pendingAttachments.length > 0 ? (
          <div className="composer-attachments">
            {pendingAttachments.map((attachment, index) => (
              <div
                className="composer-attachment-chip"
                key={`${attachment.file_id ?? attachment.relative_path ?? index}:${index}`}
              >
                <span>{attachment.original_filename ?? attachment.relative_path}</span>
                <button
                  aria-label={settings.language === "en-US" ? "Remove file" : "移除文件"}
                  type="button"
                  onClick={() => handleRemoveAttachment(index)}
                >
                  <X size={14} />
                </button>
              </div>
            ))}
          </div>
        ) : null}
        <textarea
          aria-label="输入消息"
          placeholder={
            designUploadEnabled
              ? t(settings, "可上传五金/钢料料单，也可以输入设计侧补充说明...")
              : effectiveRoleResidentKey
                ? roleWorkbench.composerPlaceholder
              : t(settings, "输入消息，查询采购订单、明细或供应商协同状态...")
          }
          rows={2}
          value={draft}
          onKeyDown={handleComposerKeyDown}
          onChange={(event) => setDraft(event.target.value)}
        />
        <div className="chat-input-footer">
          <div className="chat-input-tools">
            {designUploadEnabled ? (
              <>
                <div className="design-sheet-type-toggle" role="radiogroup" aria-label="设计上传料单类型">
                  {DESIGN_UPLOAD_SHEET_TYPES.map((option) => (
                    <button
                      aria-checked={designSheetType === option.value}
                      className="design-sheet-type-button"
                      data-active={designSheetType === option.value}
                      disabled={busy || uploadingFile}
                      key={option.value}
                      role="radio"
                      type="button"
                      onClick={() => setDesignSheetType(option.value)}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>
                <input
                  ref={fileInputRef}
                  hidden
                  type="file"
                  accept=".xls,.xlsx,.csv"
                  onChange={handleFileChange}
                />
                <button
                  className="chat-icon-button"
                  disabled={busy || uploadingFile}
                  type="button"
                  aria-label={t(settings, `上传${designUploadSheetTypeLabel(designSheetType)}料单`)}
                  title={t(settings, `上传${designUploadSheetTypeLabel(designSheetType)}料单`)}
                  onClick={handleAttachClick}
                >
                  {uploadingFile ? <Loader2 className="spin" size={18} /> : <Paperclip size={18} />}
                </button>
              </>
            ) : null}
          </div>
          <button
            className="chat-send-button"
            disabled={busy || uploadingFile || !draft.trim()}
            type="submit"
            aria-label={t(settings, "发送")}
          >
            {busy ? <Loader2 className="spin" size={18} /> : <ArrowUp size={18} />}
          </button>
        </div>
      </form>
      )}
    </section>
  );
}
