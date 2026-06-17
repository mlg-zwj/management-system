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
  AlertTriangle,
  ArrowUp,
  Bot,
  Check,
  ChevronDown,
  ChevronRight,
  ClipboardList,
  Eye,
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
  type InteractionOption,
  type InteractionSubmission,
  type InteractionState,
  type MessageWidget,
  type MessageMetrics,
  type UIAction,
} from "@/components/AiRichMessage";
import { SupplierOrderSessionPanel } from "@/components/SupplierOrderSessionPanel";
import {
  useAgentNotifications,
  type AgentNotification,
} from "@/lib/useAgentNotifications";
import {
  sendMessage,
  bootstrapProcurementApproval,
  confirmProcurementDesignImport,
  createSession,
  ensureRoleResidentSession,
  generateProductionWorkOrders,
  getPartProcessingStatus,
  getProductionMoldZipImportTask,
  importProductionMoldZip,
  ensureBuyerSupplierOrderSession,
  launchManagementMoldOutsource,
  listEmbeddedSchedulingOrderParts,
  listEmbeddedSchedulingOrders,
  listEntrustOrders,
  listEntrustProjectParts,
  listEntrustProjects,
  listManagementEquipment,
  listManagementMolds,
  listManagementParts,
  listManagementWorkOrders,
  listProductionWorkOrderCandidates,
  ensureSupplierResidentSession,
  listProcurementPurchaseOrders,
  listBuyerTaskReceiveSites,
  openProcurementApprovalDetail,
  parseProcurementDesignUpload,
  previewProductionCostSheet,
  persistLocalSessionMessage,
  publishBuyerProcurementTaskInquiry,
  runSchedulingPreplan,
  runEmbeddedPreplanPreview,
  listProcurementSuppliers,
  submitManagementProductionException,
  submitSchedulingInteraction,
  submitAccountPermissionApply,
  refreshBuyerProcurementTaskSplitDetail,
  reportSupplierOrderException,
  submitProcurementApprovalAction,
  submitProcurementQuotesToErp,
  submitProcurementReceiveSites,
  submitProcurementSupplierResponse,
  type AttachmentRef,
  type BuyerQuoteNotification,
  type BuyerProcurementTask,
  type BuyerReceiveSiteOption,
  type BuyerTaskAwardResult,
  type BuyerTaskRoutePreview,
  type DesignUploadSheetType,
  type EmbeddedSchedulingOrderPartRow,
  type EmbeddedPreplanRunResult,
  type EntrustScopeItem,
  type ManagementEntrustOrderRow,
  type ManagementEntrustProjectRow,
  type ManagementEquipmentRow,
  type ManagementMoldRow,
  type ManagementPartRow,
  type ManagementWorkOrderRow,
  type MoldZipImportTask,
  type PartProcessingStatusResult,
  type ProcurementSupplier,
  type ProcurementOrderAssignment,
  type ProcurementPurchaseOrder,
  type ProductionWorkOrderCandidate,
  type ProductionWorkOrderCandidateQuery,
  type ProductionWorkOrderGenerateResult,
  type ProductionCostSheetPreview as ProductionCostSheetPreviewResponse,
  type PublishBuyerInquiryResult,
  type ReceiveSiteAssignment,
  type StandardEvent,
  type SupplierResponseInput,
} from "@/lib/api";
import { withEmbeddedErpParams } from "@/lib/auth";
import { localizeGeneratedMessage, t } from "@/lib/localization";
import { useLocalSettings } from "@/lib/useLocalSettings";
import type { LocalSettings } from "@/lib/localSettings";
import { roleWorkbenchForRole } from "@/lib/roleProfiles";
import { useSessionStore, type PendingSessionLaunch } from "@/stores/session";
import { useWorkspaceStore } from "@/stores/workspace";

const DESIGN_UPLOAD_SHEET_TYPES: Array<{ value: DesignUploadSheetType; label: string }> = [
  { value: "hardware", label: "五金" },
  { value: "steel", label: "钢料" },
  { value: "mold_repair", label: "修模改模" },
];

type ProductionUploadType = "mold_zip" | "cost_sheet";

const PRODUCTION_UPLOAD_TYPES: Array<{ value: ProductionUploadType; label: string }> = [
  { value: "mold_zip", label: "模具 ZIP" },
  { value: "cost_sheet", label: "核算清单" },
];

const BUYER_RECEIVE_SITES = [
  {
    value: "qingdao",
    label: "青岛",
    aliases: ["qingdao", "青岛", "qd"],
    receiveSiteId: 1,
    receiveSiteType: "factory",
    receiveAddressSnapshot: "青岛",
  },
  {
    value: "jiangsu",
    label: "江苏",
    aliases: ["jiangsu", "江苏", "js"],
    receiveSiteId: 2,
    receiveSiteType: "factory",
    receiveAddressSnapshot: "江苏",
  },
] as const;

type BuyerReceiveSiteValue = (typeof BUYER_RECEIVE_SITES)[number]["value"];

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

type ApprovalProfile = "design_manager" | "purchase_manager";

type RoleCapabilities = {
  designUpload: boolean;
  approvalProfile: ApprovalProfile | null;
  buyerTasks: boolean;
  moldZipUpload?: boolean;
  workOrderGeneration?: boolean;
};

const DEFAULT_ROLE_CAPABILITIES: RoleCapabilities = {
  designUpload: false,
  approvalProfile: null,
  buyerTasks: false,
};

const ROLE_CAPABILITIES: Record<string, RoleCapabilities> = {
  design_user: { designUpload: true, approvalProfile: null, buyerTasks: false },
  designer: { designUpload: true, approvalProfile: null, buyerTasks: false },
  design_staff: { designUpload: true, approvalProfile: null, buyerTasks: false },
  design_manager: { designUpload: false, approvalProfile: "design_manager", buyerTasks: false },
  design_approver: { designUpload: false, approvalProfile: "design_manager", buyerTasks: false },
  design_supervisor: { designUpload: false, approvalProfile: "design_manager", buyerTasks: false },
  purchase_manager: { designUpload: false, approvalProfile: "purchase_manager", buyerTasks: false },
  purchase_supervisor: { designUpload: false, approvalProfile: "purchase_manager", buyerTasks: false },
  purchase_user: { designUpload: false, approvalProfile: null, buyerTasks: true },
  buyer: { designUpload: false, approvalProfile: null, buyerTasks: true },
  production_planner: { designUpload: false, approvalProfile: null, buyerTasks: false, moldZipUpload: true, workOrderGeneration: true },
  production_user: { designUpload: false, approvalProfile: null, buyerTasks: false, moldZipUpload: true, workOrderGeneration: true },
  scheduling_user: { designUpload: false, approvalProfile: null, buyerTasks: false, moldZipUpload: true, workOrderGeneration: true },
  scheduler: { designUpload: false, approvalProfile: null, buyerTasks: false, moldZipUpload: true, workOrderGeneration: true },
  entrust_production_user: { designUpload: false, approvalProfile: null, buyerTasks: false, moldZipUpload: true, workOrderGeneration: true },
  scheduling_planner: { designUpload: false, approvalProfile: null, buyerTasks: false, moldZipUpload: true, workOrderGeneration: true },
  planner: { designUpload: false, approvalProfile: null, buyerTasks: false, moldZipUpload: true, workOrderGeneration: true },
};

const SCHEDULING_CONVERSATION_ROLE_KEYS = new Set([
  "production_planner",
  "production-planner",
  "production_user",
  "production-user",
  "scheduling_user",
  "scheduling-user",
  "scheduler",
  "scheduling_planner",
  "scheduling-planner",
  "planner",
  "entrust_production_user",
]);

const OUTSOURCE_CONVERSATION_ROLE_KEYS = new Set([
  "outsource_manager",
  "outsource-manager",
  "outsource_supervisor",
  "outsource-supervisor",
  "production_outsource_manager",
  "production-outsource-manager",
  "entrust_outsource_manager",
]);

function isSchedulingConversationRole(roleKey: string): boolean {
  const normalized = normalizeRoleResidentKey(roleKey);
  return normalized ? SCHEDULING_CONVERSATION_ROLE_KEYS.has(normalized) : false;
}

function isOutsourceConversationRole(roleKey: string): boolean {
  const normalized = normalizeRoleResidentKey(roleKey);
  return normalized ? OUTSOURCE_CONVERSATION_ROLE_KEYS.has(normalized) : false;
}

type ApprovalTodoRow = {
  requestId: string;
  requestNo: string;
  title: string;
  taskId?: string;
  sourceMode?: string;
};

function roleCapabilities(roleKey: string): RoleCapabilities {
  return ROLE_CAPABILITIES[roleKey] ?? DEFAULT_ROLE_CAPABILITIES;
}

function approvalStateKey(profile: ApprovalProfile) {
  return profile === "purchase_manager" ? "purchase_manager_approval" : "design_order_transfer";
}

function approvalProfileLabel(profile: ApprovalProfile) {
  return profile === "purchase_manager" ? "采购主管审批" : "设计主管审批";
}

function designUploadSheetTypeLabel(value: DesignUploadSheetType) {
  return DESIGN_UPLOAD_SHEET_TYPES.find((item) => item.value === value)?.label ?? "五金";
}

function designUploadFileKindLabel(value: DesignUploadSheetType) {
  return value === "mold_repair" ? "图纸" : "料单";
}

function designUploadActionLabel(value: DesignUploadSheetType) {
  return `上传${designUploadSheetTypeLabel(value)}${designUploadFileKindLabel(value)}`;
}

function designUploadAccept(value: DesignUploadSheetType) {
  return value === "mold_repair" ? ".dxf" : ".xls,.xlsx,.csv";
}

function designUploadSheetTypeForFile(file: File | null, fallback: DesignUploadSheetType) {
  return file?.name.toLowerCase().endsWith(".dxf") ? "mold_repair" : fallback;
}

function productionUploadActionLabel(value: ProductionUploadType) {
  return value === "cost_sheet" ? "上传核算清单" : "上传模具 ZIP";
}

function productionUploadAccept(value: ProductionUploadType) {
  return value === "cost_sheet" ? ".xlsx,.xls" : ".zip,application/zip,application/x-zip-compressed";
}

function normalizeRoleResidentKey(value: unknown) {
  return typeof value === "string" ? value.trim().toLowerCase() : "";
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

function localMessageId(role: "assistant" | "user") {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `${role}:local:${crypto.randomUUID()}`;
  }
  return `${role}:local:${Date.now()}:${Math.random().toString(36).slice(2)}`;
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

type EmbeddedPreplanModalKind = "operations" | "timeline" | "outsource";

type EmbeddedPreplanModalState = {
  kind: EmbeddedPreplanModalKind;
  title: string;
  stats: NonNullable<MessageWidget["stats"]>;
  sections: NonNullable<MessageWidget["sections"]>;
}
type WorkflowToast = {
  id: string;
  title: string;
  step: string;
  content: string;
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
  sourceOrder?: ProcurementPurchaseOrder;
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
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function getRecordArray(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

type MoldZipProgress = {
  taskId: string | null;
  moldId: number | string | null;
  moldNo: string | null;
  status: string;
  currentStage: string | null;
  currentPartNo: string | null;
  totalJsonFiles: number;
  skeletonCreatedCount: number;
  processedPartCount: number;
  successPartCount: number;
  failedPartCount: number;
  errorSummary: string | null;
  zipFileName: string | null;
};

const MOLD_ZIP_PRE_FIRST_PART_STAGE_PERCENT: Record<string, number> = {
  pending: 1,
  uploading: 1,
  preparing_workspace: 3,
  resolving_json_root: 5,
  collecting_json_files: 7,
  building_sheet_index: 8,
  building_nc_index: 9,
  awaiting_first_part: 10,
};

const MOLD_ZIP_PART_ENRICHING_START_PERCENT = 10;
const MOLD_ZIP_REQUIREMENT_SYNCING_START_PERCENT = 95;
const MOLD_ZIP_REQUIREMENT_SYNCING_PERCENT = 99;

const MOLD_ZIP_STAGE_LABELS: Record<string, string> = {
  uploading: "上传 ZIP",
  pending: "等待后台任务启动",
  preparing_workspace: "准备导入工作区",
  resolving_json_root: "识别零件 JSON 目录",
  collecting_json_files: "收集零件 JSON 文件",
  building_sheet_index: "建立工程表索引",
  building_nc_index: "建立 NC 程序索引",
  awaiting_first_part: "等待进入第一条零件补齐",
  part_enriching: "逐零件补齐工艺与工时",
  requirement_syncing: "共享物料同步",
  completed: "全部完成",
  partial_failed: "部分失败",
  failed: "任务失败",
};

const MOLD_ZIP_STATUS_LABELS: Record<string, string> = {
  uploading: "上传中",
  pending: "导入中",
  preparing_workspace: "导入中",
  resolving_json_root: "导入中",
  collecting_json_files: "导入中",
  building_sheet_index: "导入中",
  building_nc_index: "导入中",
  awaiting_first_part: "导入中",
  part_enriching: "导入中",
  requirement_syncing: "同步物料",
  completed: "导入成功",
  partial_failed: "部分失败",
  failed: "导入失败",
};

function moldZipTaskString(source: Record<string, unknown>, ...keys: string[]) {
  for (const key of keys) {
    const value = getString(source[key])?.trim();
    if (value) {
      return value;
    }
  }
  return null;
}

function moldZipTaskNumber(source: Record<string, unknown>, ...keys: string[]) {
  for (const key of keys) {
    const value = getNumberLike(source[key]);
    if (value !== null) {
      return value;
    }
  }
  return null;
}

function normalizeMoldZipProgress(
  task: MoldZipImportTask | null | undefined,
  fallback: Partial<MoldZipProgress> = {},
): MoldZipProgress {
  const source = (task ?? {}) as Record<string, unknown>;
  const rawStatus = moldZipTaskString(source, "status") ?? fallback.status ?? "pending";
  const currentStage =
    moldZipTaskString(source, "currentStage", "current_stage") ?? fallback.currentStage ?? rawStatus;
  const totalJsonFiles = moldZipTaskNumber(source, "totalJsonFiles", "total_json_files") ?? fallback.totalJsonFiles ?? 0;
  const successPartCount =
    moldZipTaskNumber(source, "successPartCount", "success_part_count") ?? fallback.successPartCount ?? 0;
  const failedPartCount =
    moldZipTaskNumber(source, "failedPartCount", "failed_part_count") ?? fallback.failedPartCount ?? 0;
  const processedPartCount =
    moldZipTaskNumber(source, "processedPartCount", "processed_part_count") ??
    fallback.processedPartCount ??
    successPartCount + failedPartCount;
  const currentPartNo =
    moldZipTaskString(source, "currentPartNo", "current_part_no") ?? fallback.currentPartNo ?? null;
  const errorSummary = moldZipTaskString(source, "errorSummary", "error_summary") ?? fallback.errorSummary ?? null;
  const status = resolveMoldZipImportStatus({
    status: rawStatus,
    currentStage,
    currentPartNo,
    totalJsonFiles,
    processedPartCount,
    successPartCount,
    failedPartCount,
    errorSummary,
  });
  const rawMoldId = source.moldId ?? source.mold_id ?? fallback.moldId ?? null;
  const moldId = typeof rawMoldId === "string" || typeof rawMoldId === "number" ? rawMoldId : null;

  return {
    taskId: moldZipTaskString(source, "taskId", "task_id") ?? fallback.taskId ?? null,
    moldId,
    moldNo: moldZipTaskString(source, "moldNo", "mold_no") ?? fallback.moldNo ?? null,
    status,
    currentStage: resolveMoldZipImportStage({
      status,
      currentStage,
      processedPartCount,
      currentPartNo: currentPartNo ?? "",
    }),
    currentPartNo,
    totalJsonFiles,
    skeletonCreatedCount:
      moldZipTaskNumber(source, "skeletonCreatedCount", "skeleton_created_count") ??
      fallback.skeletonCreatedCount ??
      0,
    processedPartCount,
    successPartCount,
    failedPartCount,
    errorSummary,
    zipFileName:
      moldZipTaskString(source, "zipFileName", "zip_file_name") ??
      fallback.zipFileName ??
      null,
  };
}

function resolveMoldZipImportStatus(progress: Partial<MoldZipProgress>) {
  const status = String(progress.status || "").trim();
  const currentStage = String(progress.currentStage || "").trim();
  const totalJsonFiles = getNumberLike(progress.totalJsonFiles) ?? 0;
  const processedPartCount = getNumberLike(progress.processedPartCount) ?? 0;
  const successPartCount = getNumberLike(progress.successPartCount) ?? 0;
  const failedPartCount = getNumberLike(progress.failedPartCount) ?? 0;
  const errorSummary = String(progress.errorSummary || "").trim();
  const completedPartCount = successPartCount + failedPartCount;
  const stillEnriching =
    currentStage === "part_enriching" ||
    currentStage === "awaiting_first_part" ||
    Boolean(progress.currentPartNo);
  const hasKnownUnfinishedParts = totalJsonFiles > 0 && completedPartCount < totalJsonFiles;

  if (status === "completed" && hasKnownUnfinishedParts) {
    return "part_enriching";
  }

  if (status === "partial_failed" && hasKnownUnfinishedParts && !errorSummary) {
    return "part_enriching";
  }

  if (
    status === "failed" &&
    totalJsonFiles > 0 &&
    processedPartCount < totalJsonFiles &&
    failedPartCount <= 0 &&
    !errorSummary
  ) {
    return "part_enriching";
  }

  if ((status === "completed" || status === "partial_failed") && stillEnriching && hasKnownUnfinishedParts) {
    return "part_enriching";
  }

  return status;
}

function resolveMoldZipImportStage(progress: Partial<MoldZipProgress>) {
  const currentStage = String(progress.currentStage || "").trim();
  const status = resolveMoldZipImportStatus(progress);
  if (
    status === "part_enriching" &&
    (currentStage === "completed" || currentStage === "partial_failed" || currentStage === "failed")
  ) {
    return "part_enriching";
  }
  if (currentStage) {
    return currentStage;
  }

  if (status === "part_enriching") {
    const processedPartCount = getNumberLike(progress.processedPartCount) ?? 0;
    if (processedPartCount > 0 || progress.currentPartNo) {
      return "part_enriching";
    }
    return "pending";
  }

  return status;
}

function moldZipProgressPercent(progress: MoldZipProgress) {
  const status = resolveMoldZipImportStatus(progress);
  const stage = resolveMoldZipImportStage(progress);
  const totalJsonFiles = progress.totalJsonFiles;

  if (status === "completed" || status === "partial_failed" || status === "failed") {
    return 100;
  }
  if (stage === "requirement_syncing" || status === "requirement_syncing") {
    return MOLD_ZIP_REQUIREMENT_SYNCING_PERCENT;
  }
  if (Object.prototype.hasOwnProperty.call(MOLD_ZIP_PRE_FIRST_PART_STAGE_PERCENT, stage)) {
    return MOLD_ZIP_PRE_FIRST_PART_STAGE_PERCENT[stage];
  }
  if (stage === "part_enriching" || status === "part_enriching") {
    if (totalJsonFiles <= 0) {
      return MOLD_ZIP_PART_ENRICHING_START_PERCENT;
    }
    const completedPartCount = Math.max(
      progress.processedPartCount,
      progress.successPartCount + progress.failedPartCount,
    );
    const ratio = Math.min(1, Math.max(0, completedPartCount / totalJsonFiles));
    const raw =
      MOLD_ZIP_PART_ENRICHING_START_PERCENT +
      ratio * (MOLD_ZIP_REQUIREMENT_SYNCING_START_PERCENT - MOLD_ZIP_PART_ENRICHING_START_PERCENT);
    return Math.round(Math.min(MOLD_ZIP_REQUIREMENT_SYNCING_START_PERCENT, Math.max(10, raw)) * 10) / 10;
  }
  if (totalJsonFiles <= 0) {
    return 0;
  }
  return Math.round(Math.min(99, Math.max(0, (progress.processedPartCount / totalJsonFiles) * 100)) * 10) / 10;
}

function moldZipStageLabel(progress: MoldZipProgress) {
  return MOLD_ZIP_STAGE_LABELS[resolveMoldZipImportStage(progress)] ?? "-";
}

function moldZipStatusLabel(progress: MoldZipProgress) {
  return MOLD_ZIP_STATUS_LABELS[resolveMoldZipImportStatus(progress)] ?? "导入中";
}

function formatMoldZipProgressPercent(percentage: number) {
  if (percentage >= 100 || Number.isInteger(percentage)) {
    return `${Math.round(percentage)}%`;
  }
  return `${percentage.toFixed(1)}%`;
}

function isMoldZipImportFinished(status: string | null | undefined) {
  const resolvedStatus = resolveMoldZipImportStatus({ status: status ?? "" });
  return resolvedStatus === "completed" || resolvedStatus === "partial_failed" || resolvedStatus === "failed";
}

function moldZipPollInterval(progress: MoldZipProgress) {
  const status = resolveMoldZipImportStatus(progress);
  const stage = resolveMoldZipImportStage(progress);
  if (isMoldZipImportFinished(status)) {
    return 0;
  }
  if (stage === "part_enriching") {
    return 1500;
  }
  return 1500;
}

function ProductionMoldZipImportCard({
  displayPercent,
  progress,
}: {
  displayPercent: number;
  progress: MoldZipProgress;
}) {
  const percentLabel = formatMoldZipProgressPercent(displayPercent);
  const status = resolveMoldZipImportStatus(progress);
  const isFinished = isMoldZipImportFinished(status);
  const hasFailure = status === "failed" || status === "partial_failed";

  return (
    <section className="mold-zip-progress-card" data-status={status}>
      <div className="mold-zip-progress-card__header">
        <div>
          <span>模具 ZIP 导入进度</span>
          <strong>{progress.moldNo || progress.zipFileName || "模具 ZIP"}</strong>
        </div>
        <span className="mold-zip-progress-card__badge" data-status={status}>
          {isFinished ? (
            hasFailure ? (
              <XCircle size={14} />
            ) : (
              <Check size={14} />
            )
          ) : (
            <Loader2 className="spin" size={14} />
          )}
          {moldZipStatusLabel(progress)}
        </span>
      </div>
      <div className="mold-zip-progress-card__progress" aria-label={`导入进度 ${percentLabel}`}>
        <div className="mold-zip-progress-card__track">
          <span style={{ width: `${displayPercent}%` }} />
        </div>
        <strong>{percentLabel}</strong>
      </div>
      <div className="mold-zip-progress-card__meta">
        <div>
          <span>当前阶段</span>
          <strong>{moldZipStageLabel(progress)}</strong>
        </div>
        <div>
          <span>当前零件</span>
          <strong>{progress.currentPartNo || "-"}</strong>
        </div>
        <div>
          <span>骨架落库</span>
          <strong>
            {progress.skeletonCreatedCount}/{progress.totalJsonFiles}
          </strong>
        </div>
        <div>
          <span>已补齐</span>
          <strong>
            {progress.successPartCount}/{progress.totalJsonFiles}
          </strong>
        </div>
        <div>
          <span>失败数</span>
          <strong data-danger={progress.failedPartCount > 0}>{progress.failedPartCount}</strong>
        </div>
      </div>
      {progress.errorSummary ? (
        <div className="mold-zip-progress-card__alert" title={progress.errorSummary}>
          {progress.errorSummary}
        </div>
      ) : null}
    </section>
  );
}

type WorkOrderCandidateRow = {
  partId: number;
  projectNo: string;
  moldId: number | null;
  moldNo: string;
  partNo: string;
  partName: string;
  partQuantity: number;
  remainingQuantity: number;
  processName: string;
  operationCount: number;
  bomVersion: string;
  bomCount: number;
  shortageItemCount: number;
  ncProgramStatus: string;
  ncProgramStatusLabel: string;
  selectable: boolean;
  blockReason: string;
  simulatedPlanQuantity: number;
};

type WorkOrderGenerationMode = "inline";

type WorkOrderGenerationPanelState = {
  visible: boolean;
  mode: WorkOrderGenerationMode;
  loading: boolean;
  submitting: boolean;
  query: ProductionWorkOrderCandidateQuery;
  candidates: WorkOrderCandidateRow[];
  selectedPartIds: number[];
  error: string | null;
  result: ProductionWorkOrderGenerateResult | null;
  anchorMessageId: string | null;
};

type GeneratedWorkOrderCardState = {
  visible: boolean;
  result: ProductionWorkOrderGenerateResult | null;
  query: ProductionWorkOrderCandidateQuery;
  anchorMessageId: string | null;
};

const EMPTY_WORK_ORDER_GENERATION_PANEL: WorkOrderGenerationPanelState = {
  visible: false,
  mode: "inline",
  loading: false,
  submitting: false,
  query: {},
  candidates: [],
  selectedPartIds: [],
  error: null,
  result: null,
  anchorMessageId: null,
};

const EMPTY_GENERATED_WORK_ORDER_CARD: GeneratedWorkOrderCardState = {
  visible: false,
  result: null,
  query: {},
  anchorMessageId: null,
};

function normalizeProductionWorkOrderCandidate(source: ProductionWorkOrderCandidate): WorkOrderCandidateRow | null {
  const partId = getNumberLike(source.partId ?? source.part_id);
  if (!partId) {
    return null;
  }
  return {
    partId,
    projectNo: getString(source.projectNo ?? source.project_no) ?? "",
    moldId: getNumberLike(source.moldId ?? source.mold_id),
    moldNo: getString(source.moldNo ?? source.mold_no) ?? "",
    partNo: getString(source.partNo ?? source.part_no) ?? "",
    partName: getString(source.partName ?? source.part_name) ?? "",
    partQuantity: getNumberLike(source.partQuantity ?? source.part_quantity) ?? 0,
    remainingQuantity: getNumberLike(source.remainingQuantity ?? source.remaining_quantity) ?? 0,
    processName: getString(source.processName ?? source.process_name) ?? "",
    operationCount: getNumberLike(source.operationCount ?? source.operation_count) ?? 0,
    bomVersion: getString(source.bomVersion ?? source.bom_version) ?? "",
    bomCount: getNumberLike(source.bomCount ?? source.bom_count) ?? 0,
    shortageItemCount: getNumberLike(source.shortageItemCount ?? source.shortage_item_count) ?? 0,
    ncProgramStatus: getString(source.ncProgramStatus ?? source.nc_program_status) ?? "",
    ncProgramStatusLabel: getString(source.ncProgramStatusLabel ?? source.nc_program_status_label) ?? "",
    selectable: Boolean(source.selectable),
    blockReason:
      getString(source.blockReason ?? source.block_reason) ??
      getString(source.simulatedBlockReason ?? source.simulated_block_reason) ??
      "",
    simulatedPlanQuantity: getNumberLike(source.simulatedPlanQuantity ?? source.simulated_plan_quantity) ?? 0,
  };
}

function workOrderGenerationIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  if (/(待排产|已排产|预排产|正式排产|排产计划|排程|机台|设备|工序|工时|甘特|产能)/.test(text)) {
    return false;
  }
  return (
    /(可下达|可下|能下|候选).{0,12}(生产)?工单|工单.{0,12}(可下达|可下|能下|候选)/.test(text) ||
    /(生成|创建|新增|开|发|下达).{0,12}(生产)?工单|工单.{0,12}(生成|下达|创建|批量|全选)/.test(text)
  );
}

function workOrderGenerationIntentMode(content: string): "preview" | "direct" | null {
  if (!workOrderGenerationIntent(content)) {
    return null;
  }
  const text = content.trim();
  if (/(直接|自动|全部|全量|立刻|马上|帮我|给我).{0,8}(下|生成|创建|下达).{0,8}(生产)?工单|工单.{0,8}(直接|自动|全部|全量|马上|立刻).{0,8}(下达|生成|创建)/.test(text)) {
    return "direct";
  }
  return "preview";
}

function embeddedPreplanIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(预排产|预排|试排|生成预案|生成预排|排产方案)/.test(text);
}

function schedulingViewIntent(content: string): "gantt" | "machine_schedule" | "urgent_order" | null {
  const text = content.trim();
  if (!text || !/(查看|打开|看|弹窗|窗口|页面|图|计划|排程|插单)/.test(text)) {
    return null;
  }
  if (/(甘特图|甘特计划|甘特)/.test(text)) {
    return "gantt";
  }
  if (/(机台排程|机台计划|设备排程|设备计划|机器排程|资源排程)/.test(text)) {
    return "machine_schedule";
  }
  if (/(紧急)?插单|急单/.test(text)) {
    return "urgent_order";
  }
  return null;
}

function formalSchedulingIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(正式.{0,8}排[产程]|APS.{0,8}排[产程]|批量.{0,8}排[产程]|排[产程].{0,8}(正式|APS|批量))/.test(text);
}

function batchSchedulingIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(批量|全部|所有|当前.{0,8}待排产|待排产工单).{0,12}排[产程]|排[产程].{0,12}(批量|全部|所有|待排产工单)/.test(text);
}

function embeddedOutsourceSuggestionIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(委外建议|建议委外|哪些.{0,12}委外|委外处理|候选供应商|外协建议|建议外协)/.test(text);
}

function moldWholeOutsourceIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(模具|模号).{0,12}(整套|整模|整单|全部)?委外|整套.{0,8}委外/.test(text);
}

function schedulingOutsourceModalIntent(content: string) {
  const text = content.trim();
  if (!text || moldWholeOutsourceIntent(text) || embeddedOutsourceSuggestionIntent(text)) {
    return false;
  }
  return /(零件委外|工序委外|批次委外|排产.{0,8}委外|委外弹窗|打开.{0,8}委外|发起.{0,8}(零件|工序).{0,4}委外)/.test(text);
}

function schedulingRouteAdjustmentModalIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(工艺路线调整|工艺调整|路线调整|调整工艺路线|调整工艺)/.test(text);
}

function schedulingOutsourceScopeFromText(content: string): "operation" | "part" | undefined {
  const text = content.trim();
  if (/工序|工艺|operation/i.test(text)) {
    return "operation";
  }
  if (/零件|件号|part/i.test(text)) {
    return "part";
  }
  return undefined;
}

function exceptionReportIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  return /(异常处理|处理异常|异常上报|上报异常|报异常|登记异常|提交异常|新增异常)/.test(text);
}

function inferExceptionType(content: string) {
  const text = content.trim();
  if (/机台|设备|停机|故障|坏了|宕机/.test(text)) return "machine_fault";
  if (/断刀|刀具.*(异常|损坏|坏|断)|刀.*断/.test(text)) return "tool_broken";
  if (/刀具不兼容|刀具不匹配|刀具.*不兼容/.test(text)) return "tool_incompatible";
  if (/缺料|物料短缺|材料不足|物料不够|料不够/.test(text)) return "material_short";
  if (/延期|延误|超期|来不及/.test(text)) return "delay";
  if (/质量|尺寸不良|加工不良|不合格|异常品/.test(text)) return "quality_issue";
  if (/报废/.test(text)) return "scrap";
  if (/返修|返工/.test(text)) return "rework";
  return "other_issue";
}

function inferExceptionLevel(content: string) {
  const text = content.trim();
  if (/紧急|严重|急|马上|立刻|停机|宕机/.test(text)) return "urgent";
  if (/重要|影响|卡住|阻塞|延期/.test(text)) return "important";
  return "normal";
}

function extractExceptionAffectedResource(content: string) {
  const scheduledMachine = extractSchedulingMachineFromText(content);
  if (scheduledMachine) {
    return scheduledMachine;
  }
  const resource = content.match(/(?<![A-Za-z0-9_.-])(?:(?:CNC|WZ|EDM|ED|DG|CM|LB|UB|UP)-?\d{1,4}|M\d{1,2})(?![A-Za-z0-9_.-])/i);
  return resource ? resource[0].toUpperCase() : null;
}

function extractExceptionAffectedQty(content: string) {
  const explicit = content.match(/影响(?:数量)?\s*(\d+(?:\.\d+)?)/);
  const unit = content.match(/(?<![A-Za-z0-9])(\d+(?:\.\d+)?)\s*(?:件|个|pcs?)(?![A-Za-z0-9])/i);
  const value = explicit?.[1] ?? unit?.[1];
  if (!value) {
    return null;
  }
  const number = Number(value);
  return Number.isFinite(number) ? String(number) : null;
}

function extractExceptionEstHours(content: string) {
  const match = content.match(/(?:预计|预估|大概|约)?\s*(\d+(?:\.\d+)?)\s*(?:小时|h|H)/);
  if (!match) {
    return null;
  }
  const number = Number(match[1]);
  return Number.isFinite(number) ? String(number) : null;
}

function buildExceptionReportQuery(content: string, context: ReturnType<typeof schedulingPageContext>) {
  const moldNo = extractMoldNoFromText(content) ?? context.mold ?? "";
  const partNo = extractPartNoFromText(content, moldNo) ?? context.part ?? "";
  const orderNo = extractSchedulingOrderFromText(content) ?? context.order ?? "";
  const projectNo = extractPartProcessingProjectNo(content) ?? context.project ?? "";
  const affectedResource = extractExceptionAffectedResource(content) ?? "";
  const type = inferExceptionType(content);
  const affectedQty = extractExceptionAffectedQty(content);
  const estHours = extractExceptionEstHours(content);
  return {
    autoOpen: "1",
    mode: "create",
    fromAgent: "1",
    sourceType: type === "scrap" || type === "rework" ? "scrap_rework" : "production",
    sourceModule: "排产执行",
    type,
    level: inferExceptionLevel(content),
    handleType: "manual_followup",
    relatedDocType: orderNo ? "work_order" : "manual_record",
    ...(orderNo ? { relatedDocNo: orderNo, workId: orderNo } : {}),
    ...(projectNo ? { projectNo } : {}),
    ...(moldNo ? { moldNo } : {}),
    ...(partNo ? { partNo, objectType: "part", objectNo: partNo } : {}),
    ...(affectedResource ? { affectedResource, resource: affectedResource, machineResourceId: affectedResource } : {}),
    ...(affectedQty ? { affectedQty } : {}),
    ...(estHours ? { estHours } : {}),
    needPlan: "0",
    needRepair: /返修|整修/.test(content) ? "1" : "0",
    needRemold: /修模|改模/.test(content) ? "1" : "0",
    description: content,
  };
}

function extractOutsourceProjectNoFromText(content: string): string | null {
  const match = content.match(/(?<![A-Za-z0-9_.-])E\d{2}-\d{4}(?![A-Za-z0-9_.-])/i);
  return match ? match[0].toUpperCase() : null;
}

function extractOutsourceOrderNoFromText(content: string): string | null {
  const match = content.match(/(?<![A-Za-z0-9_.-])EO-\d+[^\s，,。.?？]*(?![A-Za-z0-9_.-])/i);
  return match ? match[0] : null;
}

function extractOutsourceSupplierFromText(content: string): string | null {
  const labeled = content.match(/(?:加工商|供应商|加工方)\s*(?:为|是|:|：)?\s*([^\s，,。.?？]{2,40})/);
  if (labeled?.[1]) {
    return labeled[1].trim();
  }
  return null;
}

function inferOutsourceExceptionType(content: string) {
  const text = content.trim();
  if (/延期|延误|交期|迟|逾期|还没交|晚了/.test(text)) {
    return "outsourcing_delay";
  }
  if (/质量|不合格|返工|报废|尺寸不良|加工不良|异常品/.test(text)) {
    return "outsourcing_quality_issue";
  }
  if (/单据|资料|图纸|版本|缺件|错件|数量不符|发错/.test(text)) {
    return "outsourcing_issue";
  }
  return "other_issue";
}

function outsourcePageContext(sessionState?: Record<string, unknown>) {
  const context = getRecord(sessionState?.outsource_context) ?? getRecord(sessionState?.roleContext);
  if (!context) {
    return {};
  }
  return {
    project: getString(context.projectNo ?? context.project_no ?? context.project),
    order: getString(context.orderNo ?? context.order_no ?? context.order),
    mold: getString(context.moldNo ?? context.mold_no ?? context.mold),
    part: getString(context.partNo ?? context.part_no ?? context.part),
    supplier: getString(context.supplierName ?? context.supplier_name ?? context.supplier),
  };
}

function buildOutsourceExceptionReportQuery(
  content: string,
  context: ReturnType<typeof outsourcePageContext>,
) {
  const projectNo = extractOutsourceProjectNoFromText(content) ?? context.project ?? "";
  const orderNo = extractOutsourceOrderNoFromText(content) ?? context.order ?? "";
  const moldNo = extractMoldNoFromText(content) ?? context.mold ?? "";
  const partNo = extractPartNoFromText(content, moldNo) ?? context.part ?? "";
  const supplierName = extractOutsourceSupplierFromText(content) ?? context.supplier ?? "";
  const affectedQty = extractExceptionAffectedQty(content);
  const estHours = extractExceptionEstHours(content);
  return {
    sourceType: "outsourcing",
    sourceModule: "委外订单",
    relatedDocType: "outsourcing_order",
    type: inferOutsourceExceptionType(content),
    level: inferExceptionLevel(content),
    handleType: "manual_followup",
    ownerDept: "委外",
    unit: "件",
    ...(projectNo ? { projectNo } : {}),
    ...(orderNo ? { relatedDocNo: orderNo } : {}),
    ...(moldNo ? { moldNo } : {}),
    ...(partNo ? { partNo, objectType: "part", objectNo: partNo } : {}),
    ...(supplierName ? { affectedResource: supplierName } : {}),
    ...(affectedQty ? { affectedQty } : {}),
    ...(estHours ? { estHours } : {}),
    description: content.trim() || "异常上报",
  };
}

function extractProcurementOrderNoFromText(content: string): string | null {
  const labeled = content.match(/(?:采购单|采购订单|询价单|订单号|单号)\s*(?:为|是|:|：)?\s*((?:PG|PO)\d{6,})/i);
  if (labeled?.[1]) {
    return labeled[1].toUpperCase();
  }
  const match = content.match(/(?<![A-Za-z0-9_.-])(?:PG|PO)\d{6,}(?![A-Za-z0-9_.-])/i);
  return match ? match[0].toUpperCase() : null;
}

function inferProcurementExceptionType(content: string) {
  const text = content.trim();
  if (/延期|延误|交期|逾期|没到货|未到货|没发货|未发货|来不及|晚了/.test(text)) {
    return "purchase_delay";
  }
  if (/报价|询价|比价|价格|涨价|不报价|未报价/.test(text)) {
    return "purchase_quote_issue";
  }
  if (/质量|不合格|错料|少料|数量不符|规格不符|发错/.test(text)) {
    return "purchase_quality_issue";
  }
  if (/供应商|接单|拒单|失联|不回复|未回复/.test(text)) {
    return "supplier_response_issue";
  }
  if (/缺料|物料短缺|材料不足|物料不够|料不够/.test(text)) {
    return "material_short";
  }
  return "purchase_issue";
}

function procurementPageContext(sessionState?: Record<string, unknown>) {
  const context =
    getRecord(sessionState?.procurement_context) ??
    getRecord(sessionState?.purchase_context) ??
    getRecord(sessionState?.roleContext);
  if (!context) {
    return {};
  }
  return {
    order: getString(context.orderNo ?? context.order_no ?? context.purchaseOrderNo ?? context.purchase_order_no ?? context.order),
    request: getString(context.requestNo ?? context.request_no ?? context.request),
    project: getString(context.projectNo ?? context.project_no ?? context.project),
    mold: getString(context.moldNo ?? context.mold_no ?? context.mold),
    part: getString(context.partNo ?? context.part_no ?? context.part),
    supplier: getString(context.supplierName ?? context.supplier_name ?? context.supplier),
  };
}

function buildProcurementExceptionReportQuery(
  content: string,
  context: ReturnType<typeof procurementPageContext>,
) {
  const orderNo = extractProcurementOrderNoFromText(content) ?? context.order ?? "";
  const requestNo = context.request ?? "";
  const moldNo = extractMoldNoFromText(content) ?? context.mold ?? "";
  const partNo = extractPartNoFromText(content, moldNo) ?? context.part ?? "";
  const projectNo = extractOutsourceProjectNoFromText(content) ?? context.project ?? "";
  const supplierName = extractOutsourceSupplierFromText(content) ?? context.supplier ?? "";
  const affectedQty = extractExceptionAffectedQty(content);
  const estHours = extractExceptionEstHours(content);
  return {
    sourceType: "purchase",
    sourceModule: "采购执行",
    relatedDocType: orderNo ? "purchase_order" : "manual_record",
    type: inferProcurementExceptionType(content),
    level: inferExceptionLevel(content),
    handleType: "manual_followup",
    ownerDept: "采购",
    unit: "件",
    ...(orderNo ? { relatedDocNo: orderNo, purchaseOrderNo: orderNo } : {}),
    ...(requestNo ? { requestNo } : {}),
    ...(projectNo ? { projectNo } : {}),
    ...(moldNo ? { moldNo } : {}),
    ...(partNo ? { partNo, objectType: "part", objectNo: partNo } : {}),
    ...(supplierName ? { affectedResource: supplierName } : {}),
    ...(affectedQty ? { affectedQty } : {}),
    ...(estHours ? { estHours } : {}),
    description: content.trim() || "采购异常上报",
  };
}

function partProcessingStatusIntent(content: string) {
  const text = content.trim();
  if (!text) {
    return false;
  }
  const processingKeyword = /(加工情况|加工状态|加工进度|生产情况|生产进度|报工|工序状态)/;
  return processingKeyword.test(text);
}

function schedulingOrderPartsIntent(content: string) {
  const text = content.trim();
  if (!text || !extractSchedulingOrderFromText(text)) {
    return false;
  }
  return /(零件清单|零件明细|零件列表|零件|件号|part)/i.test(text);
}

function extractMoldNoFromText(content: string): string | null {
  const text = content.trim();
  const afterLabel = text.match(/(?:模具号|模具编号|模号|模具)\s*(?:为|是|:|：)?\s*([A-Za-z0-9][A-Za-z0-9_.-]{2,48})/i);
  if (afterLabel && !/^(整套|整模|委外|全部)$/i.test(afterLabel[1])) {
    return afterLabel[1].toUpperCase();
  }
  const generic = text.match(/(?<![A-Za-z0-9_.-])M\d{3,}[A-Za-z0-9_.-]*(?![A-Za-z0-9_.-])/i);
  return generic ? generic[0].toUpperCase() : null;
}

function splitMoldPartCode(value: string | null | undefined): { moldNo: string; partNo: string } | null {
  const text = String(value ?? "").trim().toUpperCase();
  const segments = text.split("-").filter(Boolean);
  if (segments.length < 3 || !/^M\d{3,}/i.test(segments[0]) || !/^P\d+/i.test(segments[1])) {
    return null;
  }
  return {
    moldNo: segments.slice(0, 2).join("-"),
    partNo: segments.slice(2).join("-"),
  };
}

function extractPartProcessingProjectNo(content: string): string | null {
  const match = content.match(/(?:项目号|项目|project)\s*(?:是|为|:|：)?\s*([A-Za-z0-9][A-Za-z0-9_.-]{1,48})/i);
  return match ? match[1].toUpperCase() : null;
}

function extractPartNoFromText(content: string, moldNo?: string | null): string | null {
  const text = content.trim();
  const labeled = text.match(/(?:零件号|件号|料号|零件|part)\s*(?:是|为|:|：)?\s*([A-Za-z0-9][A-Za-z0-9_.-]{1,48})/i);
  if (labeled) {
    const labeledValue = labeled[1].toUpperCase();
    if (/^E\d{2}-\d{4}$/.test(labeledValue)) {
      return null;
    }
    const split = splitMoldPartCode(labeledValue);
    return split?.partNo ?? labeledValue;
  }
  const fullCode = text.match(/(?<![A-Za-z0-9_.-])M\d{3,}[A-Za-z0-9_.-]*-P\d+[A-Za-z0-9_.-]*-[A-Za-z0-9][A-Za-z0-9_.-]*(?![A-Za-z0-9_.-])/i);
  if (fullCode) {
    return splitMoldPartCode(fullCode[0])?.partNo ?? fullCode[0].toUpperCase();
  }
  const withoutMold = moldNo ? text.replace(new RegExp(moldNo.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "ig"), " ") : text;
  const token = withoutMold.match(/(?<![A-Za-z0-9_.-])([A-Za-z][A-Za-z0-9]{0,16}-[A-Za-z0-9_.-]{1,32})(?![A-Za-z0-9_.-])/i);
  if (token && !/^WO/i.test(token[1])) {
    const value = token[1].toUpperCase();
    if (/^E\d{2}-\d{4}$/.test(value)) {
      return null;
    }
    return value;
  }
  return null;
}

function resolvePartProcessingQuery(content: string, context: ReturnType<typeof schedulingPageContext>) {
  const fullCode = content.match(/(?<![A-Za-z0-9_.-])M\d{3,}[A-Za-z0-9_.-]*-P\d+[A-Za-z0-9_.-]*-[A-Za-z0-9][A-Za-z0-9_.-]*(?![A-Za-z0-9_.-])/i);
  const split = fullCode ? splitMoldPartCode(fullCode[0]) : null;
  const rawMoldNo = split?.moldNo ?? extractMoldNoFromText(content);
  const normalizedMold = splitMoldPartCode(rawMoldNo)?.moldNo ?? rawMoldNo;
  const partNo = split?.partNo ?? extractPartNoFromText(content, normalizedMold);
  return {
    moldNo: normalizedMold,
    partNo,
    projectNo: extractPartProcessingProjectNo(content) ?? context.project ?? "",
  };
}

function partProcessingPromptStorageKey(sessionId: string) {
  return `agent:part-processing-prompt:${sessionId}`;
}

function readStoredPartProcessingPrompt(sessionId: string): string | null {
  if (typeof window === "undefined") {
    return null;
  }
  try {
    const value = window.localStorage.getItem(partProcessingPromptStorageKey(sessionId));
    return value?.trim() || null;
  } catch {
    return null;
  }
}

function writeStoredPartProcessingPrompt(sessionId: string, partNo: string | null) {
  if (typeof window === "undefined") {
    return;
  }
  try {
    const key = partProcessingPromptStorageKey(sessionId);
    if (partNo?.trim()) {
      window.localStorage.setItem(key, partNo.trim().toUpperCase());
    } else {
      window.localStorage.removeItem(key);
    }
  } catch {
    // 本地存储不可用时仍使用组件内存状态。
  }
}

function moldOutsourcePromptStorageKey(sessionId: string) {
  return `agent:mold-outsource-prompt:${sessionId}`;
}

function readStoredMoldOutsourcePrompt(sessionId: string) {
  if (typeof window === "undefined") {
    return false;
  }
  try {
    return window.localStorage.getItem(moldOutsourcePromptStorageKey(sessionId)) === "1";
  } catch {
    return false;
  }
}

function writeStoredMoldOutsourcePrompt(sessionId: string, pending: boolean) {
  if (typeof window === "undefined") {
    return;
  }
  try {
    const key = moldOutsourcePromptStorageKey(sessionId);
    if (pending) {
      window.localStorage.setItem(key, "1");
    } else {
      window.localStorage.removeItem(key);
    }
  } catch {
    // 本地存储不可用时仍使用组件内存状态。
  }
}

function hasRecentMoldOutsourcePrompt(messages: ChatMessage[]) {
  const recentMessages = messages.slice(-8);
  let promptSeen = false;
  for (const message of recentMessages) {
    if (message.role !== "assistant") {
      continue;
    }
    const content = String(message.content || "");
    const meta = String(message.meta || "");
    const actionType = String(message.interaction?.actionType || "");
    if (actionType === "management.mold_outsource.confirm" || /确认.*整套模具.*委外/.test(content)) {
      promptSeen = false;
    }
    if (meta === "模具委外" && /请告诉我模具号|哪套模具|模具号/.test(content)) {
      promptSeen = true;
    }
  }
  return promptSeen;
}

function isBareMoldNoText(content: string) {
  const moldNo = extractMoldNoFromText(content);
  if (!moldNo) {
    return false;
  }
  const normalizedContent = content.replace(/[\s,，。.;；:：]/g, "").toUpperCase();
  return normalizedContent === moldNo.replace(/[\s,，。.;；:：]/g, "").toUpperCase();
}

function hasRecentMoldWholeOutsourceContext(messages: ChatMessage[]) {
  const recentMessages = messages.slice(-12);
  let contextSeen = false;
  for (const message of recentMessages) {
    const content = String(message.content || "");
    const meta = String(message.meta || "");
    const actionType = String(message.interaction?.actionType || "");
    if (actionType === "management.mold_outsource.confirm") {
      contextSeen = false;
      continue;
    }
    if (message.role === "user" && moldWholeOutsourceIntent(content)) {
      contextSeen = true;
      continue;
    }
    if (
      message.role === "assistant" &&
      (meta === "模具委外" || /模具委外|整套模具|哪套模具|请告诉我模具号/.test(content))
    ) {
      contextSeen = true;
    }
  }
  return contextSeen;
}

function extractSchedulingOrderFromText(content: string): string | null {
  const match = content.match(/(?<![A-Za-z0-9_.-])WO[A-Za-z0-9_.-]{4,}(?![A-Za-z0-9_.-])/i);
  return match ? match[0].toUpperCase() : null;
}

function extractSchedulingPreplanSessionFromText(content: string): string | null {
  const match = content.match(
    /(?<![A-Za-z0-9_.-])(?:PP[A-Za-z0-9_.-]{4,}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})(?![A-Za-z0-9_.-])/i,
  );
  return match ? match[0] : null;
}

function expandSchedulingWorkOrderRange(startOrder: string, endOrder: string): string[] {
  const startMatch = startOrder.toUpperCase().match(/^(WO.*?)(\d+)$/);
  const endMatch = endOrder.toUpperCase().match(/^(WO.*?)(\d+)$/);
  if (!startMatch || !endMatch || startMatch[1] !== endMatch[1]) {
    return [startOrder.toUpperCase(), endOrder.toUpperCase()];
  }
  const startNumber = Number(startMatch[2]);
  const endNumber = Number(endMatch[2]);
  if (!Number.isSafeInteger(startNumber) || !Number.isSafeInteger(endNumber) || startNumber > endNumber) {
    return [startOrder.toUpperCase(), endOrder.toUpperCase()];
  }
  const width = startMatch[2].length;
  return Array.from({ length: endNumber - startNumber + 1 }, (_, index) => (
    `${startMatch[1]}${String(startNumber + index).padStart(width, "0")}`
  ));
}

function extractSchedulingOrdersFromText(content: string): string[] {
  const matches = content.match(/(?<![A-Za-z0-9_.-])WO[A-Za-z0-9_.-]{4,}(?![A-Za-z0-9_.-])/gi) ?? [];
  const rangeMatches = Array.from(
    content.matchAll(
      /(?<![A-Za-z0-9_.-])(WO[A-Za-z0-9_.-]*\d+)\s*(?:到|至|-|~|－|—)\s*(WO[A-Za-z0-9_.-]*\d+)(?![A-Za-z0-9_.-])/gi,
    ),
  );
  const expandedOrders: string[] = [];
  for (const match of rangeMatches) {
    expandedOrders.push(...expandSchedulingWorkOrderRange(match[1], match[2]));
  }
  return Array.from(new Set([...expandedOrders, ...matches.map((item) => item.toUpperCase())]));
}

function extractSchedulingMachineFromText(content: string): string | null {
  const text = content.trim();
  const afterLabel = text.match(/(?:机台|设备|资源)\s*(?:为|是|:|：)?\s*([A-Za-z][A-Za-z0-9_-]{1,24})/i);
  if (afterLabel) {
    return afterLabel[1].toUpperCase();
  }
  const beforeLabel = text.match(/(?<![A-Za-z0-9_.-])([A-Za-z][A-Za-z0-9_-]{1,24})\s*(?:机台|设备|资源)/i);
  if (beforeLabel) {
    return beforeLabel[1].toUpperCase();
  }
  return null;
}

function schedulingPageContext(sessionState?: Record<string, unknown>) {
  const context = getRecord(sessionState?.scheduling_context);
  if (!context) {
    return {};
  }
  return {
    order: getString(context.lastOrder) ?? getString(context.order),
    part: getString(context.lastPart) ?? getString(context.part),
    mold: getString(context.lastMold) ?? getString(context.mold),
    project: getString(context.project),
  };
}

function extractSchedulingModeFromText(content: string): "backward" | "forward" | undefined {
  if (/倒排/.test(content)) {
    return "backward";
  }
  if (/正排/.test(content)) {
    return "forward";
  }
  return undefined;
}

function extractWorkOrderCandidateQuery(content: string, fallbackMoldNo?: string | null): ProductionWorkOrderCandidateQuery {
  const text = content.trim();
  const moldMatch = text.match(/[A-Za-z]\d{4,}[A-Za-z0-9]*(?:-[A-Za-z0-9]+)?/);
  const moldNo = moldMatch?.[0] ?? fallbackMoldNo ?? "";
  return moldNo ? { moldNo } : {};
}

function workOrderGenerationStats(candidates: WorkOrderCandidateRow[]) {
  const selectable = candidates.filter((item) => item.selectable);
  const blocked = candidates.filter((item) => !item.selectable);
  const reasonSummary = blocked.reduce<Record<string, number>>((summary, item) => {
    const reason = item.blockReason || "未满足生成条件";
    summary[reason] = (summary[reason] ?? 0) + 1;
    return summary;
  }, {});
  return {
    total: candidates.length,
    selectableCount: selectable.length,
    blockedCount: blocked.length,
    reasonSummary,
  };
}

function formatWorkOrderReasonSummary(summary: Record<string, number>) {
  const entries = Object.entries(summary);
  if (!entries.length) {
    return "当前结果均可生成";
  }
  return entries.map(([reason, count]) => `${reason}${count > 1 ? `${count}个` : ""}`).join("，");
}

function generatedDetailsOf(result: ProductionWorkOrderGenerateResult | null) {
  if (!result) {
    return [];
  }
  return result.generatedDetails ?? result.generated_details ?? [];
}

function skippedDetailsOf(result: ProductionWorkOrderGenerateResult | null) {
  if (!result) {
    return [];
  }
  return result.skippedDetails ?? result.skipped_details ?? [];
}

function generatedWorkOrderDetailsOf(result: ProductionWorkOrderGenerateResult | null) {
  return generatedDetailsOf(result).filter((item) => item && typeof item === "object");
}

function workOrderGenerateCount(result: ProductionWorkOrderGenerateResult | null, key: string, snakeKey: string) {
  if (!result) {
    return 0;
  }
  return getNumberLike(result[key] ?? result[snakeKey]) ?? 0;
}

function workOrderDetailText(item: Record<string, unknown>, ...keys: string[]) {
  for (const key of keys) {
    const value = getString(item[key]);
    if (value) {
      return value;
    }
  }
  return "";
}

function workOrderNumbersFromResult(result: ProductionWorkOrderGenerateResult | null) {
  return generatedWorkOrderDetailsOf(result)
    .map((item) => workOrderDetailText(item, "orderNo", "order_no", "workOrderNo", "work_order_no", "workOrderCode", "work_order_code"))
    .filter(Boolean);
}

function formatGeneratedWorkOrderNumbers(result: ProductionWorkOrderGenerateResult | null) {
  const orderNos = Array.from(new Set(workOrderNumbersFromResult(result)));
  if (!orderNos.length) {
    return "后端未返回工单编号";
  }
  if (orderNos.length === 1) {
    return `工单编号为 ${orderNos[0]}`;
  }
  return `工单编号为 ${orderNos[0]} 到 ${orderNos[orderNos.length - 1]}，共 ${orderNos.length} 张`;
}

function workOrderPreplanSuggestionActions(
  query: ProductionWorkOrderCandidateQuery,
  result?: ProductionWorkOrderGenerateResult | null,
): UIAction[] {
  const orderNos = Array.from(new Set(workOrderNumbersFromResult(result ?? null)));
  const moldNo = getString(query.moldNo);
  if (orderNos.length === 1) {
    const prompt = `只对本次刚生成的工单 ${orderNos[0]} 做预排产`;
    return [suggestedQuestionAction("做预排产", prompt, "medium", "仅预排本次刚生成的工单")];
  }
  if (orderNos.length > 1) {
    const prompt = `只对本次刚生成的 ${orderNos.length} 张工单进行预排产，工单编号为 ${orderNos[0]} 到 ${orderNos[orderNos.length - 1]}`;
    return [suggestedQuestionAction("批量预排产", prompt, "medium", "仅预排本次刚生成的工单")];
  }
  if (moldNo) {
    return [suggestedQuestionAction("进入预排产", `给模具 ${moldNo} 的可下达工单做预排产`, "medium")];
  }
  return [suggestedQuestionAction("进入预排产", "只对本次刚生成的生产工单做预排产", "medium")];
}

function workOrderBlockCategory(row: WorkOrderCandidateRow) {
  const text = `${row.blockReason} ${row.ncProgramStatus} ${row.ncProgramStatusLabel} ${row.bomVersion}`.toLowerCase();
  if (/nc|程序|加工程序|刀路|program/.test(text)) {
    return "缺程序";
  }
  if (/缺料|物料|齐套|bom|库存|shortage|material/.test(text)) {
    return "缺料";
  }
  return "其他原因";
}

function blockedWorkOrderReasonMessage(candidates: WorkOrderCandidateRow[]) {
  if (!candidates.length) {
    return "没可下工单：没有查询到可分析的零件数据。";
  }
  const blockedRows = candidates.filter((item) => !item.selectable);
  const rows = blockedRows.length ? blockedRows : candidates;
  const categorySummary = rows.reduce<Record<string, number>>((summary, row) => {
    const category = workOrderBlockCategory(row);
    summary[category] = (summary[category] ?? 0) + 1;
    return summary;
  }, {});
  const detailSummary = rows.reduce<Record<string, number>>((summary, row) => {
    const reason = row.blockReason || row.ncProgramStatusLabel || "未满足生成条件";
    summary[reason] = (summary[reason] ?? 0) + 1;
    return summary;
  }, {});
  const categoryText = Object.entries(categorySummary)
    .map(([reason, count]) => `${reason} ${count} 个`)
    .join("，");
  const detailText = Object.entries(detailSummary)
    .slice(0, 5)
    .map(([reason, count]) => `${reason}${count > 1 ? ` ${count} 个` : ""}`)
    .join("；");
  return `没可下工单：${categoryText || "未满足生成条件"}。${detailText ? `具体原因：${detailText}。` : ""}`;
}

function ProductionWorkOrderGenerationCard({
  state,
  onRefresh,
  onToggle,
  onToggleAll,
  onSubmit,
}: {
  state: WorkOrderGenerationPanelState;
  onRefresh: () => void;
  onToggle: (partId: number) => void;
  onToggleAll: () => void;
  onSubmit: () => void;
}) {
  const stats = workOrderGenerationStats(state.candidates);
  const selectedSet = new Set(state.selectedPartIds);
  const selectableIds = state.candidates.filter((item) => item.selectable).map((item) => item.partId);
  const allSelected = selectableIds.length > 0 && selectableIds.every((partId) => selectedSet.has(partId));
  const queryText = [state.query.moldNo, state.query.partNo, state.query.partName].filter(Boolean).join(" / ");
  return (
    <section className="work-order-generation-card">
      <div className="work-order-generation-card__header">
        <div>
          <span>生产工单生成</span>
          <strong>{queryText || "全部候选零件"}</strong>
        </div>
        <button disabled={state.loading || state.submitting} type="button" onClick={onRefresh}>
          {state.loading ? <Loader2 className="spin" size={14} /> : <RefreshCw size={14} />}
          <span>刷新</span>
        </button>
      </div>

      <div className="work-order-generation-card__stats">
        <div>
          <span>候选零件</span>
          <strong>{stats.total}</strong>
        </div>
        <div>
          <span>可生成</span>
          <strong>{stats.selectableCount}</strong>
        </div>
        <div>
          <span>不可生成</span>
          <strong data-danger={stats.blockedCount > 0}>{stats.blockedCount}</strong>
        </div>
        <div>
          <span>已勾选</span>
          <strong>{state.selectedPartIds.length}</strong>
        </div>
      </div>

      {state.error ? <div className="work-order-generation-card__alert">{state.error}</div> : null}
      {!state.error && stats.blockedCount > 0 ? (
        <div className="work-order-generation-card__note">{formatWorkOrderReasonSummary(stats.reasonSummary)}</div>
      ) : null}

      <div className="work-order-generation-card__toolbar">
        <button disabled={state.loading || state.submitting || selectableIds.length === 0} type="button" onClick={onToggleAll}>
          {allSelected ? "取消全选" : "全选可生成"}
        </button>
        <button
          className="work-order-generation-card__primary"
          disabled={state.loading || state.submitting || state.selectedPartIds.length === 0}
          type="button"
          onClick={onSubmit}
        >
          {state.submitting ? <Loader2 className="spin" size={14} /> : <Check size={14} />}
          <span>批量生成工单</span>
        </button>
      </div>

      <div className="work-order-generation-card__table" aria-busy={state.loading}>
        <div className="work-order-generation-card__row" data-header="true">
          <span></span>
          <span>模具 / 零件</span>
          <span>NC</span>
          <span>物料</span>
          <span>结果</span>
        </div>
        {state.loading ? (
          <div className="work-order-generation-card__empty">
            <Loader2 className="spin" size={16} />
            <span>正在读取候选零件</span>
          </div>
        ) : state.candidates.length > 0 ? (
          state.candidates.slice(0, 80).map((row) => (
            <div className="work-order-generation-card__row" data-disabled={!row.selectable} key={row.partId}>
              <label>
                <input
                  checked={selectedSet.has(row.partId)}
                  disabled={!row.selectable || state.submitting}
                  type="checkbox"
                  onChange={() => onToggle(row.partId)}
                />
              </label>
              <span title={`${row.moldNo} / ${row.partNo} ${row.partName}`}>
                <strong>{row.partNo || "-"}</strong>
                <small>{row.moldNo || "-"} · {row.partName || "-"}</small>
              </span>
              <span>{row.ncProgramStatusLabel || (row.ncProgramStatus === "ready" ? "齐全" : "-")}</span>
              <span>
                {row.bomCount > 0 && row.shortageItemCount <= 0 ? "已齐套" : row.blockReason || row.bomVersion || "-"}
              </span>
              <span>{row.selectable ? `可生成${row.simulatedPlanQuantity || row.remainingQuantity || 1}件` : row.blockReason || "不可生成"}</span>
            </div>
          ))
        ) : (
          <div className="work-order-generation-card__empty">未查询到可分析的零件数据</div>
        )}
      </div>

      {state.candidates.length > 80 ? (
        <div className="work-order-generation-card__note">当前卡片显示前 80 条，批量生成仍按已勾选项提交。</div>
      ) : null}
    </section>
  );
}

function GeneratedWorkOrdersCard({ state }: { state: GeneratedWorkOrderCardState }) {
  const result = state.result;
  const details = generatedWorkOrderDetailsOf(result);
  const generatedCount = workOrderGenerateCount(result, "generatedWorkOrderCount", "generated_work_order_count");
  const skippedCount = workOrderGenerateCount(result, "skippedPartCount", "skipped_part_count");
  const queryText = [state.query.moldNo, state.query.partNo, state.query.partName].filter(Boolean).join(" / ");
  return (
    <section className="generated-work-orders-card">
      <div className="generated-work-orders-card__header">
        <div>
          <span>生产工单</span>
          <strong>{queryText || "本次下达结果"}</strong>
        </div>
        <span>{generatedCount} 张工单{skippedCount > 0 ? `，跳过 ${skippedCount} 个` : ""}</span>
      </div>
      <div className="generated-work-orders-card__list">
        {details.length ? (
          details.slice(0, 12).map((item, index) => {
            const orderNo = workOrderDetailText(item, "orderNo", "order_no", "workOrderNo", "work_order_no", "workOrderCode", "work_order_code");
            const partNo = workOrderDetailText(item, "partNo", "part_no");
            const partName = workOrderDetailText(item, "partName", "part_name");
            const moldNo = workOrderDetailText(item, "moldNo", "mold_no") || state.query.moldNo || "";
            const quantity =
              getNumberLike(item.planQuantity ?? item.plan_quantity ?? item.quantity ?? item.qty) ??
              getNumberLike(item.generatedQuantity ?? item.generated_quantity);
            return (
              <article className="generated-work-orders-card__item" key={`${orderNo || "order"}:${index}`}>
                <strong>{orderNo || "新工单"}</strong>
                <div>
                  <span>{partNo || "-"}</span>
                  <span>{partName || "未返回零件名称"}</span>
                </div>
                <small>
                  {moldNo ? `模具 ${moldNo}` : "模具 -"}
                  {quantity ? ` · 数量 ${quantity}` : ""}
                </small>
              </article>
            );
          })
        ) : (
          <div className="generated-work-orders-card__empty">后端未返回可展示的工单明细。</div>
        )}
      </div>
      {details.length > 12 ? (
        <div className="generated-work-orders-card__note">当前卡片显示前 12 张工单。</div>
      ) : null}
    </section>
  );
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

function isSupplierExceptionReportedStatus(status: string | null | undefined) {
  return (status ?? "").trim().toLowerCase() === "exception_reported";
}

function schedulingIdempotencyKey(actionType: string, values: Record<string, unknown>) {
  const existing = getString(values.idempotencyKey) ?? getString(values.idempotency_key);
  if (existing) {
    return existing;
  }
  const scope = [
    getString(values.order) ?? getString(values.orderNo) ?? getString(values.order_no),
    getString(values.part) ?? getString(values.partNo) ?? getString(values.part_no),
    getString(values.outsourceKey) ?? getString(values.target),
  ]
    .filter(Boolean)
    .join(":");
  const nonce =
    typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
      ? crypto.randomUUID()
      : `${Date.now()}:${Math.random().toString(36).slice(2)}`;
  return `scheduling:${actionType}:${scope || "conversation"}:${nonce}`;
}

function isSchedulingConfirmAction(actionType: string) {
  return (
    actionType === "scheduling.formal_schedule.confirm" ||
    actionType === "scheduling.batch_schedule.confirm" ||
    actionType === "scheduling.outsource.confirm"
  );
}

function designImportInteractionIdempotencyKey(interaction: InteractionRequest) {
  if (interaction.actionType !== "procurement.design_import.confirm") {
    return null;
  }
  const values = getRecord(interaction.values) ?? {};
  return getString(values.idempotencyKey) ?? getString(values.idempotency_key);
}

function warehouseSelectionPrompt(submission: InteractionSubmission) {
  const values = getRecord(submission.interaction.values) ?? {};
  const moldNo = getString(values.moldNo) ?? getString(values.mold_no);
  const selectedWarehouse =
    getString(submission.value) ??
    getString(submission.option?.value) ??
    getString(submission.option?.label);
  if (!selectedWarehouse || !moldNo) {
    return null;
  }
  return `查看 ${selectedWarehouse} ${moldNo} 零件明细`;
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

type CostSheetPreviewColumn = {
  key: string;
  label: string;
  index: number;
};

type CostSheetPreviewSheet = {
  name: string;
  rowCount: number;
  columnCount: number;
  columns: CostSheetPreviewColumn[];
  rows: Array<Record<string, unknown>>;
};

type CostSheetPreview = {
  id: string;
  fileName: string;
  sheets: CostSheetPreviewSheet[];
  summary: unknown;
};

const COST_SHEET_CARD_ROW_LIMIT = 5;
const COST_SHEET_CARD_COLUMN_LIMIT = 6;
const COST_SHEET_MODAL_ROW_LIMIT = 300;
const COST_SHEET_MODAL_COLUMN_LIMIT = 80;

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

function normalizeCostSheetPreview(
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

function costSheetPreviewDataFromWidget(widget: MessageWidget): ProductionCostSheetPreviewResponse | null {
  const record = getRecord(widget);
  if (!record || getString(record.type) !== "production_cost_sheet_preview") {
    return null;
  }
  return (getRecord(record.data) ?? record) as ProductionCostSheetPreviewResponse;
}

function costSheetPreviewForMessage(
  message: ChatMessage,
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

function withoutCostSheetPreviewWidgets(widgets: MessageWidget[] | undefined): MessageWidget[] | undefined {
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

function CostSheetPreviewCard({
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

function CostSheetPreviewModal({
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
    prompt: getString(action.prompt ?? action.question ?? action.message ?? action.content),
    routePath: getString(action.routePath) ?? getString(action.route_path),
    routeQuery:
      action.routeQuery && typeof action.routeQuery === "object"
        ? (action.routeQuery as Record<string, unknown>)
        : action.route_query && typeof action.route_query === "object"
          ? (action.route_query as Record<string, unknown>)
          : undefined,
    messageId: getString(action.messageId) ?? getString(action.message_id),
    notificationId:
      typeof action.notificationId === "number"
        ? action.notificationId
        : typeof action.notification_id === "number"
          ? action.notification_id
          : undefined,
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

const SUGGESTED_QUESTION_ACTION = "chat.suggested_question.send";
const ERP_PAGE_OPEN_ACTION = "erp.page.open";
const CONVERSATION_FOCUS_ACTION = "agent.conversation.focus";
const MATERIAL_SHIP_KEYWORDS = /(发料|原料发货|原料发出|物料发出|发原料|发物料)/;
const PRODUCT_RECEIPT_KEYWORDS = /(成品收货|确认收货|到货确认)/;
/** 委外 AI 对话内应直接发消息执行的意图，不应被推导成 ERP 页面跳转 */
const OUTSOURCE_IN_CHAT_KEYWORDS =
  /(决策|询价|查看报价|定标|选标|催单|催办|催一下|跟进|上报异常|报异常|登记异常|匹配加工商|帮我下单|下单给|有哪些异常|异常列表|打开.*页|去.*菜单)/;

function shouldExecuteOutsourcePromptInChat(prompt = ""): boolean {
  return OUTSOURCE_IN_CHAT_KEYWORDS.test(String(prompt || "").trim());
}

function normalizeOutsourceRoutePath(routePath = ""): string {
  const path = String(routePath || "").trim();
  if (!path) {
    return "";
  }
  return path.replace(/^\/entrust\//, "/outsource/");
}

function buildOutsourceNavigateFromPrompt(
  prompt = "",
  payload: Record<string, unknown> = {},
): UIAction | null {
  const text = String(prompt || "").trim();
  if (shouldExecuteOutsourcePromptInChat(text)) {
    return null;
  }
  const orderId = payload.orderId ?? payload.order_id;
  const projectNo = payload.projectNo ?? payload.project_no;
  const eoMatch = text.match(/\b(EO|SO)-\d{10}-\d{4}\b/i);
  const projectMatch = text.match(/\bE\d{2}-\d{4}\b/i);
  const routeQuery: Record<string, string> = { from: "agent", autoOpen: "1" };
  if (orderId != null && orderId !== "") {
    routeQuery.order_id = String(orderId);
  } else if (eoMatch) {
    routeQuery.orderNo = eoMatch[0];
  } else if (projectMatch) {
    routeQuery.projectNo = projectMatch[0];
  }
  if (MATERIAL_SHIP_KEYWORDS.test(text)) {
    return {
      id: `navigate-material-ship-${routeQuery.order_id || routeQuery.orderNo || "unknown"}`,
      title: "打开原料发货",
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/material-ship",
      routeQuery,
      riskLevel: "medium",
    };
  }
  if (PRODUCT_RECEIPT_KEYWORDS.test(text)) {
    return {
      id: `navigate-product-receipt-${routeQuery.order_id || routeQuery.orderNo || "unknown"}`,
      title: "打开成品收货",
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/product-receipt",
      routeQuery,
      riskLevel: "medium",
    };
  }
  if (eoMatch || (orderId != null && orderId !== "")) {
    return {
      id: `navigate-order-${routeQuery.order_id || routeQuery.orderNo || "unknown"}`,
      title: "打开委外工单",
      actionType: ERP_PAGE_OPEN_ACTION,
      routePath: "/outsource/order",
      routeQuery,
      riskLevel: "low",
    };
  }
  return null;
}

function suggestedQuestionAction(
  title: string,
  prompt: string,
  riskLevel: string = "low",
  description?: string,
): UIAction {
  const normalizedPrompt = prompt.trim();
  return {
    id: `suggested-question:${normalizedPrompt}`,
    label: title,
    title,
    description: description ?? normalizedPrompt,
    actionType: SUGGESTED_QUESTION_ACTION,
    riskLevel,
    prompt: normalizedPrompt,
  };
}

function uiActionPrompt(action: UIAction): string {
  return getString((action as UIAction & { prompt?: unknown }).prompt) ?? "";
}

function firstWidgetRowValue(widgets: MessageWidget[] | undefined, keys: string[]): string | null {
  for (const widget of widgets ?? []) {
    for (const section of widget.sections ?? []) {
      for (const row of section.rows ?? []) {
        for (const key of keys) {
          const value = getString(row[key]);
          if (value) {
            return value;
          }
        }
      }
    }
  }
  return null;
}

function firstWidgetStatValue(widgets: MessageWidget[] | undefined, labels: string[]): string | null {
  const normalizedLabels = new Set(labels);
  for (const widget of widgets ?? []) {
    for (const stat of widget.stats ?? []) {
      const label = getString(stat.label);
      const value = getString(stat.value);
      if (label && value && normalizedLabels.has(label)) {
        return value;
      }
    }
  }
  return null;
}

function firstSchedulingOrderFromMessage(message: ChatMessage): string | null {
  const textCandidates = [
    message.content,
    ...(message.widgets ?? []).flatMap((widget) => [widget.title ?? "", widget.subtitle ?? ""]),
    firstWidgetStatValue(message.widgets, ["工单号", "工单"]),
    firstWidgetRowValue(message.widgets, ["order", "orderNo", "workOrderNo", "reference"]),
  ];
  for (const candidate of textCandidates) {
    const order = extractSchedulingOrderFromText(String(candidate ?? ""));
    if (order) {
      return order;
    }
  }
  return null;
}

function firstSchedulingResourceFromMessage(message: ChatMessage): string | null {
  return firstWidgetRowValue(message.widgets, ["resource", "machine", "machineName", "equipment"]) ?? null;
}

function firstSchedulingPreplanSessionFromMessage(message: ChatMessage): string | null {
  const textCandidates = [
    message.content,
    ...(message.widgets ?? []).flatMap((widget) => [widget.title ?? "", widget.subtitle ?? ""]),
    firstWidgetStatValue(message.widgets, ["会话", "预排产会话"]),
  ];
  for (const candidate of textCandidates) {
    const sessionId = extractSchedulingPreplanSessionFromText(String(candidate ?? ""));
    if (sessionId) {
      return sessionId;
    }
  }
  return null;
}

function messageWidgetTypes(message: ChatMessage): Set<string> {
  return new Set((message.widgets ?? []).map((widget) => getString(widget.type) ?? "").filter(Boolean));
}

function messageHasWidgetType(message: ChatMessage, candidates: string[]): boolean {
  const types = messageWidgetTypes(message);
  return candidates.some((candidate) => types.has(candidate));
}

function schedulingSuggestedQuestionActions(message: ChatMessage): UIAction[] {
  if (message.role !== "assistant") {
    return [];
  }
  const actions: UIAction[] = [];
  const order = firstSchedulingOrderFromMessage(message);
  const resource = firstSchedulingResourceFromMessage(message);
  const preplanSessionId = firstSchedulingPreplanSessionFromMessage(message);
  const add = (title: string, prompt: string, riskLevel = "low") => {
    actions.push(suggestedQuestionAction(title, prompt, riskLevel));
  };

  if (messageHasWidgetType(message, ["scheduling.list_orders"])) {
    if (order) {
      add("查看工单零件", `查看 ${order} 的零件`);
      add("查看工序工时", `查看 ${order} 的工序工时`);
      add("做正排预排产", `给 ${order} 做正排预排产`, "medium");
      add("做倒排预排产", `给 ${order} 做倒排预排产`, "medium");
    }
  } else if (messageHasWidgetType(message, ["scheduling.order_parts", "scheduling.order.parts"])) {
    if (order) {
      add("查看工序工时", `查看 ${order} 的工序工时`);
      add("做正排预排产", `给 ${order} 做正排预排产`, "medium");
      add("做倒排预排产", `给 ${order} 做倒排预排产`, "medium");
    }
    add("查看机台排程", "查看机台排程");
  } else if (messageHasWidgetType(message, ["scheduling.part_operations", "part.processing.status"])) {
    if (resource) {
      add("按设备看排程", `按设备 ${resource} 查看机台排程`);
    } else {
      add("查看机台排程", "查看机台排程");
    }
    if (order) {
      add("做正排预排产", `给 ${order} 做正排预排产`, "medium");
      add("做倒排预排产", `给 ${order} 做倒排预排产`, "medium");
    }
    add("查看甘特图", "查看甘特图");
  } else if (messageHasWidgetType(message, ["scheduling.preplan.preview"])) {
    if (order) {
      add("正式排产确认", `进入 ${order} 的正式排产确认`, "high");
    } else {
      add("批量排产确认", "进入当前预排产方案的批量正式排产确认", "high");
    }
    if (preplanSessionId) {
      add("查看委外建议", `查看预排产会话 ${preplanSessionId} 的委外建议`);
      add("读取预排结果", `查看预排产会话 ${preplanSessionId} 的预排产结果`);
    } else {
      add("查看委外建议", "查看刚才预排产方案里的委外建议");
    }
    add("发起工序委外", "发起工序委外", "high");
    add("发起零件委外", "发起零件委外", "high");
    add("查看甘特图", "查看甘特图");
    if (resource) {
      add("按设备看排程", `按设备 ${resource} 查看机台排程`);
    } else {
      add("查看机台排程", "查看机台排程");
    }
  } else if (messageHasWidgetType(message, ["scheduling.outsource.suggestion"])) {
    add("发起工序委外", "发起工序委外", "high");
    add("发起零件委外", "发起零件委外", "high");
    add("发起整套委外", "发起模具整套委外", "high");
    if (preplanSessionId) {
      add("读取预排结果", `查看预排产会话 ${preplanSessionId} 的预排产结果`);
    }
    add("查看甘特图", "查看甘特图");
    if (resource) {
      add("按设备看排程", `按设备 ${resource} 查看机台排程`);
    } else {
      add("查看机台排程", "查看机台排程");
    }
  } else if (messageHasWidgetType(message, ["scheduling.machine_schedule"])) {
    add("查看甘特图", "查看甘特图");
    if (order) {
      add("查看工序工时", `查看 ${order} 的工序工时`);
    }
    add("查看待排产工单", "看看现在有哪些工单待排产");
  }

  return actions;
}

function mergeUiActionsWithSuggestions(message: ChatMessage, inheritedSuggestions: UIAction[] = []): UIAction[] | undefined {
  const existing = message.uiActions ?? [];
  const suggestions = schedulingSuggestedQuestionActions(message);
  if (!existing.length && !suggestions.length && !inheritedSuggestions.length) {
    return undefined;
  }
  const seen = new Set<string>();
  const merged: UIAction[] = [];
  for (const action of [...existing, ...suggestions, ...inheritedSuggestions]) {
    const key = `${action.actionType ?? ""}:${uiActionPrompt(action) || action.title || action.label || action.id || ""}`;
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);
    merged.push(action);
  }
  return merged;
}

function latestSuggestedQuestionActions(messages: ChatMessage[]): UIAction[] {
  for (let i = messages.length - 1; i >= 0; i--) {
    const message = messages[i];
    if (message.role !== "assistant") {
      continue;
    }
    const merged = mergeUiActionsWithSuggestions(message) ?? [];
    const suggestions = merged.filter(
      (action) => action.actionType === SUGGESTED_QUESTION_ACTION && Boolean(action.prompt),
    );
    if (suggestions.length > 0) {
      return suggestions;
    }
  }
  return [];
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

function isSendFailureMessage(message: ChatMessage) {
  const meta = (message.meta ?? "").trim().toLowerCase();
  return message.role === "assistant" && (meta === "发送失败" || meta === "send failed");
}

function removeStaleSendFailureMessages(messages: ChatMessage[]) {
  let latestNonFailureSeq = -Infinity;
  for (const message of messages) {
    if (!isSendFailureMessage(message)) {
      latestNonFailureSeq = Math.max(latestNonFailureSeq, message.seq ?? -Infinity);
    }
  }
  return messages.filter((message) => {
    if (!isSendFailureMessage(message)) {
      return true;
    }
    return (message.seq ?? Infinity) >= latestNonFailureSeq;
  });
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
  return typeof record.id === "string" && record.payload && typeof record.payload === "object"
    ? (record as ProcurementOrderAssignment)
    : null;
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
  const orders = supplierOrderSession
    ? [
        {
          id: supplierOrderSession.id,
          order: supplierOrderSession,
          seq: Number.MAX_SAFE_INTEGER - 9_000,
        },
      ]
    : supplierOrderItems;
  const supplierOrderSeqById = new Map(orders.map((item) => [item.id, item.seq]));
  const supplierOrderSeqByPurchaseOrderId = new Map(orders.map((item) => [item.order.purchaseOrderId, item.seq]));
  const supplierOrderSeqByOrderNo = new Map(
    orders
      .map((item) => [supplierOrderTimelineOrderNo(item.order), item.seq] as const)
      .filter(([orderNo]) => Boolean(orderNo)),
  );
  const items: ConversationTimelineItem[] = messages.map((message, index) => ({
    kind: "message",
    key: `message:${message.id}`,
    seq: supplierExceptionMessageSeq(
      message,
      index,
      supplierOrderSeqById,
      supplierOrderSeqByPurchaseOrderId,
      supplierOrderSeqByOrderNo,
    ),
    index,
    message,
  }));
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
        const payloadId = getString(event.payload.id);
        messages.push({
          id: payloadId || `${role}:event:${event.seq}`,
          seq: event.seq,
          role,
          content:
            role === "assistant"
              ? assistantContent(event.payload)
              : getString(event.payload.content) ?? "",
          meta: getString(event.payload.meta) ?? (role === "user" ? userMeta : assistantMeta),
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
    timeZone: "Asia/Shanghai",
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
    timeZone: "Asia/Shanghai",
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
  "warehouseInboundQuantity",
  "warehouse_inbound_quantity",
  "factoryInboundQuantity",
  "factory_inbound_quantity",
  "outsourceCompanyQuantity",
  "outsource_company_quantity",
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
  "factoryArrivalQuantity",
  "factory_arrival_quantity",
  "outsourceProcessorQuantity",
  "outsource_processor_quantity",
];

const PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS = [
  "supplierDeliveryQuantity",
  "supplier_delivery_quantity",
  "supplierDeliveredQuantity",
  "supplier_delivered_quantity",
  "factoryDeliveryQuantity",
  "factory_delivery_quantity",
  "outsourceDeliveryQuantity",
  "outsource_delivery_quantity",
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
    return mergePurchaseWorkbenchDeliveryMetrics(
      dedupePurchaseWorkbenchDetails(groupDetails),
      allDetails,
    );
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

function purchaseWorkbenchDeliveryMergeKey(row: Record<string, unknown>) {
  const materialNo =
    firstCompactText(
      [row],
      [
        "materialNo",
        "material_no",
        "partNo",
        "part_no",
        "itemCode",
        "item_code",
        "specification",
        "specificationText",
        "specification_text",
        "materialMark",
        "material_mark",
      ],
    ) ?? "";
  if (!materialNo.trim()) {
    return null;
  }
  const moldNo = firstCompactText([row], ["moldNo", "mold_no", "projectNo", "project_no"]) ?? "";
  return `${materialNo.trim().toLowerCase()}|${moldNo.trim().toLowerCase()}`;
}

function mergePurchaseWorkbenchDeliveryMetrics(
  baseDetails: Record<string, unknown>[],
  latestDetails: Record<string, unknown>[],
) {
  if (baseDetails.length === 0 || latestDetails.length === 0) {
    return baseDetails;
  }
  const latestByKey = new Map<string, Record<string, unknown>>();
  for (const detail of latestDetails) {
    const key = purchaseWorkbenchDeliveryMergeKey(detail);
    if (key) {
      latestByKey.set(key, detail);
    }
  }
  if (latestByKey.size === 0) {
    return baseDetails;
  }
  return baseDetails.map((detail) => {
    const key = purchaseWorkbenchDeliveryMergeKey(detail);
    const latest = key ? latestByKey.get(key) : undefined;
    return latest ? { ...detail, ...latest } : detail;
  });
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
  const detailRecords = records.length > 0 ? [records[0]] : [];
  const executionRecords = detailRecords.length > 0 ? detailRecords : records;
  const required = firstPositiveNumber(executionRecords, [
    "requiredQuantity",
    "required_quantity",
    "demandQuantity",
    "demand_quantity",
    "quantity",
    "qty",
  ]) ?? firstPositiveNumber(records, [
    "requiredQuantity",
    "required_quantity",
    "demandQuantity",
    "demand_quantity",
    "quantity",
    "qty",
  ]);
  const inboundQuantity = firstPositiveNumber(executionRecords, PURCHASE_WORKBENCH_INBOUND_QUANTITY_KEYS);
  if (inboundQuantity !== null && inboundQuantity > 0) {
    if (required !== null && inboundQuantity < required) {
      return `部分入库 ${formatNumber(inboundQuantity)}/${formatNumber(required)}`;
    }
    return `已入库 ${formatNumber(inboundQuantity)}`;
  }

  const inboundStatus = firstCompactText(executionRecords, PURCHASE_WORKBENCH_INBOUND_STATUS_KEYS);
  if (inboundStatus) {
    return normalizedWarehouseStatusText(inboundStatus) ?? inboundStatus;
  }

  const arrivalQuantity = firstPositiveNumber(executionRecords, PURCHASE_WORKBENCH_ARRIVAL_QUANTITY_KEYS);
  if (arrivalQuantity !== null && arrivalQuantity > 0) {
    return "已到货，待入库";
  }
  const arrivalStatus = firstCompactText(executionRecords, PURCHASE_WORKBENCH_ARRIVAL_STATUS_KEYS);
  if (arrivalStatus) {
    return normalizedWarehouseStatusText(arrivalStatus) ?? arrivalStatus;
  }

  const deliveryQuantity = firstPositiveNumber(executionRecords, PURCHASE_WORKBENCH_DELIVERY_QUANTITY_KEYS);
  if (deliveryQuantity !== null && deliveryQuantity > 0) {
    if (required !== null && deliveryQuantity < required) {
      return `部分发货 ${formatNumber(deliveryQuantity)}/${formatNumber(required)}，待到货`;
    }
    return "已发货，待到货";
  }
  const deliveryStatus = firstCompactText(executionRecords, PURCHASE_WORKBENCH_DELIVERY_STATUS_KEYS);
  if (deliveryStatus) {
    return normalizedWarehouseStatusText(deliveryStatus) ?? deliveryStatus;
  }

  const directWarehouseStatus = firstCompactText(executionRecords, PURCHASE_WORKBENCH_WAREHOUSE_STATUS_KEYS);
  if (directWarehouseStatus) {
    return normalizedWarehouseStatusText(directWarehouseStatus) ?? directWarehouseStatus;
  }

  if (hasPurchaseWorkbenchRecordArray(executionRecords, ["inbounds", "inboundRecords", "inbound_records"])) {
    return "有入库记录，待核对明细";
  }
  if (hasPurchaseWorkbenchRecordArray(executionRecords, ["arrivals", "arrivalConfirms", "arrival_confirms"])) {
    return "有到货记录，待入库";
  }
  if (
    hasPurchaseWorkbenchRecordArray(executionRecords, [
      "shipments",
      "deliveryPlans",
      "delivery_plans",
      "deliveryRecords",
      "delivery_records",
    ]) ||
    executionRecords.some((record) => getRecord(record?.lastShipment) || getRecord(record?.lastDelivery))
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
  const completedStatuses = ["submitted_to_erp", "quote_submitted_to_erp", "closed", "completed", "done"];
  const backendDecisionStatuses = [
    "no_supplier_accepted",
    "quote_rejected_pending_backend_decision",
    "supplier_rejected_pending_backend_decision",
    "supplier_timeout_pending_backend_decision",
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
    hasAssignmentStatus(["accepted", "order_accepted", "supplier_order_accepted", "submitted_to_erp"])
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
      "quoted",
      "quote_collected",
      "awaiting_backend_order",
      "quote_rejected_pending_backend_decision",
      "supplier_rejected_pending_backend_decision",
      "supplier_timeout_pending_backend_decision",
      "no_supplier_accepted",
      "awaiting_supplier_acceptance",
    ].includes(normalized) ||
    hasAssignmentStatus(["quoted"])
  ) {
    return { label: "待下单", tone: "success" };
  }
  if (pendingSplitStatuses.includes(normalized)) {
    return { label: "待拆单", tone: "pending" };
  }
  if (
    ["quote_collecting", "published", "awaiting_quote", "inquiry_sent"].includes(normalized) ||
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
    materialTypeLabel: input.materialTypeLabel ?? input.label,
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
  const assignmentStatuses = assignments.map((assignment) => assignment.status);
  const status = purchaseStatusFromRaw(order.status, {
    businessStage: order.businessStage,
    priceStatus: order.priceStatus,
    assignmentStatuses,
  });
  const supplierName =
    firstCompactText(
      assignments.map((assignment) => ({
        supplierName: assignment.supplierName,
        supplierCode: assignment.supplierCode,
      })),
      ["supplierName", "supplierCode"],
    ) ?? undefined;
  const orderSupplierIds = assignments.map((assignment) => assignment.id).filter((id): id is string => Boolean(id));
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

function purchaseWorkbenchDetailMergeKey(detail: PurchaseWorkbenchDetail) {
  const moldNo = detail.moldNo?.trim().toLowerCase() ?? "";
  const partNo = detail.partNo?.trim().toLowerCase();
  if (partNo) {
    return `${partNo}|${moldNo}`;
  }
  const specification = detail.specification?.trim().toLowerCase();
  if (specification && specification !== "-") {
    return `${specification}|${moldNo}`;
  }
  return `${detail.itemName.trim().toLowerCase()}|${moldNo}`;
}

function purchaseWorkbenchDetailProgressScore(detail: PurchaseWorkbenchDetail) {
  const deliveredQuantity = getNumberLike(detail.deliveredQuantityLabel) ?? 0;
  const inboundQuantity = getNumberLike(detail.inboundQuantityLabel) ?? 0;
  const hasProgressText =
    !detail.warehouseStatusLabel.includes("未发货") &&
    !detail.warehouseStatusLabel.includes("未查到发货记录");
  return deliveredQuantity * 100 + inboundQuantity * 10 + (hasProgressText ? 1 : 0);
}

function mergePurchaseWorkbenchGroupDetails(
  left: PurchaseWorkbenchDetail[],
  right: PurchaseWorkbenchDetail[],
) {
  const byKey = new Map<string, PurchaseWorkbenchDetail>();
  [...left, ...right].forEach((detail, index) => {
    const key = purchaseWorkbenchDetailMergeKey(detail) || `detail:${index}`;
    const current = byKey.get(key);
    if (!current || purchaseWorkbenchDetailProgressScore(detail) > purchaseWorkbenchDetailProgressScore(current)) {
      byKey.set(key, detail);
    }
  });
  return Array.from(byKey.values());
}

function purchaseWorkbenchDetailsDeliveredTotal(details: PurchaseWorkbenchDetail[]) {
  return details.reduce((sum, detail) => sum + (getNumberLike(detail.deliveredQuantityLabel) ?? 0), 0);
}

function purchaseWorkbenchDetailsTotalQuantity(details: PurchaseWorkbenchDetail[]) {
  return details.reduce((sum, detail) => sum + (getNumberLike(detail.totalQuantityLabel) ?? 0), 0);
}

function withMergedPurchaseWorkbenchGroupProgress(
  group: PurchaseWorkbenchGroup,
  details: PurchaseWorkbenchDetail[],
) {
  const totalQuantity = purchaseWorkbenchDetailsTotalQuantity(details);
  const totalCount = totalQuantity > 0 ? totalQuantity : Math.max(group.totalCount, details.length);
  const completedCount = Math.min(totalCount, purchaseWorkbenchDetailsDeliveredTotal(details));
  const progressPercent = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
  const nextGroup = {
    ...group,
    details,
    totalCount,
    completedCount,
    progressPercent,
    progressLabel: purchaseProgressLabel(completedCount, totalCount),
  };
  return { ...nextGroup, contextLines: purchaseWorkbenchContextLines(nextGroup) };
}

function mergePurchaseWorkbenchGroups(
  current: PurchaseWorkbenchGroup,
  incoming: PurchaseWorkbenchGroup,
) {
  const preferred =
    purchaseStatusRank(incoming.statusTone) >= purchaseStatusRank(current.statusTone) ? incoming : current;
  const details = mergePurchaseWorkbenchGroupDetails(current.details, incoming.details);
  return withMergedPurchaseWorkbenchGroupProgress(preferred, details);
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
        .map(purchaseWorkbenchMaterialTypeTag)
        .filter((label): label is string => Boolean(label && label !== "物料")),
    ),
  );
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
  const addGroup = (group: PurchaseWorkbenchGroup) => {
    const key = `${group.projectLabel}:${group.orderLabel}:${group.label}`;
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
    } else {
      groupsByKey.set(key, mergePurchaseWorkbenchGroups(current, group));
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

  const orderByLabel = new Map<string, ProcurementPurchaseOrder>();
  for (const order of input.orders) {
    [
      purchaseOrderDisplayLabel(order),
      order.orderNo,
      order.requestNo,
      order.externalOrderId,
      order.requestKey,
      order.id,
    ].forEach((value) => {
      if (typeof value === "string" && value.trim()) {
        orderByLabel.set(value.trim(), order);
      }
    });
  }
  const projects = new Map<string, Map<string, PurchaseWorkbenchGroup[]>>();
  for (const group of groupsByKey.values()) {
    const project = projects.get(group.projectLabel) ?? new Map<string, PurchaseWorkbenchGroup[]>();
    project.set(group.orderLabel, [...(project.get(group.orderLabel) ?? []), group]);
    projects.set(group.projectLabel, project);
  }

  const projectNodes = Array.from(projects.entries())
    .map(([projectLabel, orderMap]) => {
      const orders = Array.from(orderMap.entries())
        .map(([orderLabel, groups]) => ({
          id: `${projectLabel}:${orderLabel}`,
          label: orderLabel,
          sourceOrder: orderByLabel.get(orderLabel.trim()),
          materialTypeLabels: purchaseWorkbenchMaterialTypeLabels(groups),
          groups: groups.sort((left, right) => left.label.localeCompare(right.label, "zh-CN")),
          ...aggregatePurchaseNode(groups),
        }))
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
      : `${queryInstruction}查到供应商任务ID后调用 procurement_action 的 followup_status`;
    const followupGuard =
      "请优先执行采购跟单 action；如果缺少真实供应商任务ID，才先用采购查询 skill 补齐 ID，不能凭空编造业务 ID。";
    return `${followupGuard}\n请跟进采购工作台中 ${path}。${actionLead}，向供应商发送跟单询问：“${message}”${supplierTaskTarget}。请使用下面的采购跟单payload调用 procurement_action.followup_status。\n采购跟单payload：${JSON.stringify(payload)}\n回复采购人员时请明确说明已向供应商发送跟单询问；如果已有供应商回复，请反馈能否按时交付、当前进度、风险和建议动作。\n已知上下文：${context}。\n${snapshot}`;
  }
  if (action === "exception") {
    const orderNo = group.queryOrderNo ?? group.rawOrderLabel ?? group.orderLabel;
    const supplier = group.supplierName ? `，供应商：${group.supplierName}` : "";
    const deadline = group.deadlineLabel ? `，交期：${group.deadlineLabel}` : "";
    return `异常上报 ${orderNo}${supplier}${deadline}。${context}。\n${snapshot}`;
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

function buyerQuoteMatchesPurchaseOrder(notification: BuyerQuoteNotification, order: ProcurementPurchaseOrder) {
  const orderIds = [
    order.id,
    order.orderNo,
    order.requestNo,
    order.externalOrderId,
    order.requestKey,
  ]
    .filter((value): value is string => typeof value === "string" && value.trim().length > 0)
    .map((value) => value.trim());
  return [
    notification.purchaseOrderId,
    notification.orderNo,
    notification.requestNo,
  ].some((value) => typeof value === "string" && orderIds.includes(value.trim()));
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

function supplierExceptionMessageSeq(
  message: ChatMessage,
  index: number,
  supplierOrderSeqById: Map<string, number>,
  supplierOrderSeqByPurchaseOrderId: Map<string, number>,
  supplierOrderSeqByOrderNo: Map<string, number>,
) {
  if (message.interaction?.actionType !== "procurement.supplier_exception.submit") {
    return message.seq ?? Number.MAX_SAFE_INTEGER - 20_000 + index;
  }
  const values = message.interaction.values ?? {};
  const explicitAnchorSeq = getNumber(values.timelineAnchorSeq);
  const orderSupplierId = getString(values.timelineAnchorId) ?? getString(values.orderSupplierId);
  const purchaseOrderId = getString(values.purchaseOrderId);
  const orderNo =
    getString(values.purchaseOrderNo) ??
    getString(values.orderNo) ??
    getString(values.relatedDocNo);
  const anchorSeq =
    explicitAnchorSeq ??
    (orderSupplierId ? supplierOrderSeqById.get(orderSupplierId) : undefined) ??
    (purchaseOrderId ? supplierOrderSeqByPurchaseOrderId.get(purchaseOrderId) : undefined) ??
    (orderNo ? supplierOrderSeqByOrderNo.get(orderNo) : undefined);
  if (anchorSeq !== undefined) {
    return anchorSeq + supplierExceptionTimelineOffset(anchorSeq, index);
  }
  return message.seq ?? Number.MAX_SAFE_INTEGER - 20_000 + index;
}

function supplierExceptionTimelineOffset(anchorSeq: number, index: number) {
  return Math.abs(anchorSeq) > 1_000_000_000_000 ? 1 + index : 0.1 + index / 1000;
}

function supplierOrderTimelineOrderNo(order: ProcurementOrderAssignment) {
  return (
    getString(order.payload.orderNo) ??
    getString(order.payload.order_no) ??
    getString(order.payload.purchaseOrderNo) ??
    getString(order.payload.purchase_order_no) ??
    getString(order.order?.orderNo) ??
    getString(order.order?.order_no) ??
    ""
  );
}

function purchaseWorkbenchSupplierStatusLabel(status: string | null | undefined) {
  const normalized = String(status || "").toLowerCase();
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
  return (
    ["accepted", "order_accepted", "supplier_order_accepted"].includes(task.status.toLowerCase()) ||
    task.statusLabel === "已接单"
  );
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

function purchaseWorkbenchSupplierStatusRank(task: PurchaseWorkbenchSupplierTask) {
  if (purchaseWorkbenchSupplierTaskIsAccepted(task)) {
    return 5;
  }
  if (["awaiting_supplier_acceptance", "accept_pending", "pending_acceptance", "published"].includes(task.status.toLowerCase())) {
    return 4;
  }
  if (purchaseWorkbenchSupplierTaskHasQuote(task)) {
    return 3;
  }
  if (purchaseWorkbenchSupplierTaskIsRejectedOrClosed(task)) {
    return 2;
  }
  return 1;
}

function purchaseWorkbenchSupplierTaskFromAssignment(
  assignment: ProcurementOrderAssignment,
): PurchaseWorkbenchSupplierTask {
  const reply = getRecord(assignment.reply) ?? {};
  const payload = getRecord(assignment.payload) ?? {};
  return {
    id: assignment.id,
    supplierId: assignment.supplierId,
    supplierCode: assignment.supplierCode,
    supplierName: assignment.supplierName,
    priorityIndex: assignment.priorityIndex,
    status: assignment.status,
    statusLabel: purchaseWorkbenchSupplierStatusLabel(assignment.status),
    finalConfirmedPrice:
      getNumberLike(reply.finalConfirmedPrice ?? reply.final_confirmed_price) ??
      getNumberLike(payload.finalConfirmedPrice ?? payload.final_confirmed_price),
    deliveryDate: getString(reply.deliveryDate ?? reply.delivery_date),
    deliveryDays: getNumberLike(reply.deliveryDays ?? reply.delivery_days),
    quotedAt: getString(assignment.repliedAt ?? reply.quotedAt ?? reply.quoted_at),
    deadlineAt: assignment.deadlineAt,
    submittedAt: assignment.submittedAt,
    closedAt: assignment.closedAt,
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
    const statusSource =
      existing && purchaseWorkbenchSupplierStatusRank(existing) > purchaseWorkbenchSupplierStatusRank(task)
        ? existing
        : task;
    byId.set(key, {
      ...(existing ?? {}),
      ...task,
      status: statusSource.status,
      statusLabel: statusSource.statusLabel,
      quoteNotification: task.quoteNotification ?? existing?.quoteNotification ?? null,
    });
    for (const alias of aliases) {
      aliasToKey.set(alias, key);
    }
  }
  return Array.from(byId.values()).sort(
    (left, right) => (left.priorityIndex ?? 9999) - (right.priorityIndex ?? 9999),
  );
}

function purchaseWorkbenchSupplierTasksFromOrder(
  order: ProcurementPurchaseOrder,
  quoteItems: BuyerQuoteTimelineItem[] = [],
) {
  const assignmentTasks = (order.assignments ?? []).map(purchaseWorkbenchSupplierTaskFromAssignment);
  const quoteTasks = quoteItems
    .filter((item) => buyerQuoteMatchesPurchaseOrder(item.notification, order))
    .map((item) => purchaseWorkbenchSupplierTaskFromQuote(item.notification));
  return mergePurchaseWorkbenchSupplierTasks([...assignmentTasks, ...quoteTasks]);
}

function purchaseWorkbenchVisibleSupplierTasks(
  tone: PurchaseWorkbenchStatusTone,
  tasks: PurchaseWorkbenchSupplierTask[],
) {
  if (tone === "success") {
    return tasks.filter(purchaseWorkbenchSupplierTaskHasQuote);
  }
  if (tone === "accepting") {
    return tasks.filter(
      (task) => purchaseWorkbenchSupplierTaskIsAcceptanceCandidate(task) || task.statusLabel === "已拒绝",
    );
  }
  if (tone === "done") {
    const accepted = tasks.filter(purchaseWorkbenchSupplierTaskIsAccepted);
    return accepted.length > 0 ? accepted : tasks.filter(purchaseWorkbenchSupplierTaskHasQuote);
  }
  return tasks;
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

function isQuotePublishOrder(order: ProcurementPurchaseOrder) {
  return order.businessStage !== "purchase" && order.payload?.requiresPrice !== false;
}

function buyerTaskPublishMessage(task: BuyerProcurementTask, result: PublishBuyerInquiryResult) {
  const routePreviews = Array.isArray(result.routePreviews) ? result.routePreviews : [];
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
  const messages: string[] = [];

  if (awards.length > 0) {
    messages.push(
      `ERP 已识别已有价格，已自动确认供应商并推送接单：${awards.map(awardResultSummary).join("、")}`,
    );
  } else if (pricedRoutes.length > 0) {
    messages.push(
      `ERP 已识别已有价格，等待确认供应商/下单：${pricedRoutes.map(pricedRoutePreviewSummary).join("、")}`,
    );
  }
  if (orderNos.length > 0) {
    const prefix = quoteRoutes.length > 0 ? "ERP 判断需询价" : "已提交拆单";
    messages.push(`${prefix}，已开始自动询价：${orderNos.join("、")}`);
  }
  if (manualRoutes.length > 0) {
    messages.push(
      `ERP 要求人工复核：${manualRoutes
        .map((route) => `${routePreviewLabel(route)} ${route.routeReason ?? ""}`.trim())
        .join("、")}`,
    );
  }
  if (blockedRoutes.length > 0) {
    messages.push(
      `ERP 已阻断部分分组：${blockedRoutes
        .map((route) => `${routePreviewLabel(route)} ${route.routeReason ?? ""}`.trim())
        .join("、")}`,
    );
  }
  if (previewErrors.length > 0) {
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
  const quoteOrders = result.orders.filter(isQuotePublishOrder);
  const purchaseOrders = result.orders.filter((order) => order.businessStage === "purchase");
  const steps: string[] = [];

  if (quoteRoutes.length > 0 || quoteOrders.length > 0 || previewErrors.length > 0) {
    steps.push("自动询价/供应商报价");
  }
  if (awards.length > 0 || purchaseOrders.length > 0) {
    steps.push("自动派单/供应商接单");
  }
  if (manualRoutes.length > 0 || pricedRoutes.length > 0) {
    steps.push("人工复核/确认供应商");
  }
  if (blockedRoutes.length > 0) {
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
  const names = group.candidateSupplierNames?.length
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
            (rawGroup
              ? receiveSiteValueFromGroup(rawGroup, receiveSiteOptions)
              : defaultBuyerReceiveSite(receiveSiteOptions)?.value);
          const name =
            item.buyerTaskGroupName ??
            (item.ruleLabel && item.ruleLabel !== "未同步规则类别" ? item.ruleLabel : item.label) ??
            `拆单分组 ${index + 1}`;
          const groupDetails = item.details;
          const details = groupDetails;
          const suppliers: unknown[] = [];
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
                  <strong>{name}</strong>
                  <span>{details.length} 条明细</span>
                  <span>{suppliers.length > 0 ? `${suppliers.length} 家候选供应商` : "暂无候选供应商"}</span>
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

function PurchaseWorkbenchGroupDetailContent({
  busy,
  group,
  relatedGroups,
  receiveSites,
  showSplitPanel,
  onPublishSplit,
}: {
  busy: boolean;
  group: PurchaseWorkbenchGroup;
  relatedGroups: PurchaseWorkbenchGroup[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  showSplitPanel: boolean;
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

function purchaseWorkbenchOrderDeliveryDetails(order: PurchaseWorkbenchOrderNode) {
  const byId = new Map<string, PurchaseWorkbenchDetail>();
  const pushDetail = (detail: PurchaseWorkbenchDetail) => {
    const key = purchaseWorkbenchDetailMergeKey(detail) || `${detail.id}:${detail.itemName}:${detail.specification}`;
    const current = byId.get(key);
    if (!current || purchaseWorkbenchDetailProgressScore(detail) > purchaseWorkbenchDetailProgressScore(current)) {
      byId.set(key, detail);
    }
  };
  for (const group of order.groups) {
    for (const detail of group.details) {
      pushDetail(detail);
    }
  }
  if (!order.sourceOrder) {
    return Array.from(byId.values());
  }

  const sourceOrder = order.sourceOrder;
  const payload = getRecord(sourceOrder.payload) ?? {};
  const erpPayload = getRecord(payload.erpPayload);
  const assignments = Array.isArray(sourceOrder.assignments) ? sourceOrder.assignments : [];
  const assignmentRecords = assignments.flatMap((assignment) =>
    expandPurchaseWorkbenchRecords([assignment, getRecord(assignment.payload), getRecord(assignment.reply)]),
  );
  const rawDetails = dedupePurchaseWorkbenchDetails([
    ...detailRowsFromRecord(sourceOrder as unknown as Record<string, unknown>),
    ...detailRowsFromRecord(payload),
    ...detailRowsFromRecord(erpPayload),
    ...assignments.flatMap((assignment) => [
      ...detailRowsFromRecord(assignment as unknown as Record<string, unknown>),
      ...detailRowsFromRecord(getRecord(assignment.payload)),
      ...detailRowsFromRecord(getRecord(assignment.reply)),
      ...detailRowsFromRecord(getRecord(assignment.order)),
    ]),
  ]);
  const sourceRecords = expandPurchaseWorkbenchRecords([
    sourceOrder as unknown as Record<string, unknown>,
    payload,
    erpPayload,
    ...assignmentRecords,
  ]);
  const fallbackProjectLabel =
    firstMoldLabel([payload, erpPayload, ...assignmentRecords], order.label) ?? purchaseProjectLabel(order.label);
  const fallbackMaterialTypeLabel = materialGroupLabelFromRecords(sourceRecords, rawDetails, "物料");
  const fallbackSplitTypeLabel = splitTypeLabelFromRecords(sourceRecords, rawDetails);
  const fallbackStatusLabel = order.statusLabel;
  rawDetails.forEach((detail, index) =>
    pushDetail(
      normalizePurchaseWorkbenchDetail(detail, index, {
        sourceRecords,
        fallbackMoldNo: fallbackProjectLabel,
        fallbackMaterialTypeLabel,
        fallbackSplitTypeLabel,
        fallbackStatusLabel,
      }),
    ),
  );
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
  const group =
    order.groups.find((item) => item.orderSupplierIds?.includes(task.id)) ??
    order.groups.find((item) => item.supplierCode && item.supplierCode === task.supplierCode) ??
    order.groups.find((item) => item.supplierName && item.supplierName === task.supplierName) ??
    order.groups[0];
  if (!group) {
    return null;
  }
  const orderSupplierIds = Array.from(new Set([task.id, ...(group.orderSupplierIds ?? [])].filter(Boolean)));
  return {
    ...group,
    orderSupplierIds,
    supplierCode: task.supplierCode || group.supplierCode,
    supplierName: task.supplierName || group.supplierName,
  };
}

function PurchaseWorkbenchSupplierProgressList({
  busy = false,
  supplierTasks,
  title = "供应商询价状态",
  onOpenQuote,
  onFollowup,
  onReportException,
}: {
  busy?: boolean;
  supplierTasks: PurchaseWorkbenchSupplierTask[];
  title?: string;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
  onFollowup?: (task: PurchaseWorkbenchSupplierTask) => void;
  onReportException?: (task: PurchaseWorkbenchSupplierTask) => void;
}) {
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
      <div className="purchase-workbench-supplier-progress-toggle" data-static="true">
        <ClipboardList size={16} />
        <strong>{title}</strong>
        <span>{headerSummary}</span>
      </div>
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
    </section>
  );
}

function PurchaseWorkbenchOrderSupplierStatus({
  busy,
  order,
  quoteItems,
  todoOnly = false,
  onFollowup,
  onReportException,
  onOpenQuote,
}: {
  busy: boolean;
  order: PurchaseWorkbenchOrderNode;
  quoteItems: BuyerQuoteTimelineItem[];
  todoOnly?: boolean;
  onFollowup: (group: PurchaseWorkbenchGroup) => void;
  onReportException: (group: PurchaseWorkbenchGroup) => void;
  onOpenQuote: (notification: BuyerQuoteNotification) => void;
}) {
  if (!order.sourceOrder) {
    return (
      <div className="purchase-workbench-detail-empty">
        当前订单还没有同步到供应商询价任务。
      </div>
    );
  }
  const supplierTasks = purchaseWorkbenchVisibleSupplierTasks(
    order.statusTone,
    purchaseWorkbenchSupplierTasksFromOrder(order.sourceOrder, quoteItems),
  );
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
        title={
          order.statusTone === "done"
            ? "接单供应商与发货明细"
            : order.statusTone === "accepting"
              ? "供应商接单队列"
              : order.statusTone === "success"
                ? "供应商报价状态"
                : "供应商询价状态"
        }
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

function purchaseWorkbenchRelatedDetailCount(groups: PurchaseWorkbenchGroup[]) {
  return groups.reduce((sum, item) => sum + item.details.length, 0);
}

function PurchaseWorkbenchPanel({
  busy,
  error,
  loading,
  quoteItems,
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
  quoteItems: BuyerQuoteTimelineItem[];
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
                          {order.materialTypeLabels.map((label) => (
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
                            const relatedGroups = purchaseWorkbenchRelatedSplitGroups(order, group);
                            const isPendingSplitGroup = isPendingBuyerTaskSplitGroup(group);
                            const detailCount = isPendingSplitGroup
                              ? purchaseWorkbenchRelatedDetailCount(relatedGroups)
                              : group.details.length;
                            const fixedGroupCount = relatedGroups.length;
                            const primaryAction = purchaseWorkbenchPrimaryAction(group);
                            const title = isPendingSplitGroup ? "拆单处理" : group.ruleLabel || group.label;
                            const canShowPrimaryAction = !todoOnly || primaryAction === "split";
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
                                {isPendingSplitGroup ? null : (
                                  <button
                                    aria-expanded={isGroupExpanded(group.id)}
                                    type="button"
                                    onClick={() => toggleGroup(group.id)}
                                  >
                                    <Eye size={14} />
                                    <span>明细</span>
                                  </button>
                                )}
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
                                  <PurchaseWorkbenchGroupDetailContent
                                    busy={busy}
                                    group={group}
                                    relatedGroups={relatedGroups}
                                    receiveSites={receiveSites}
                                    showSplitPanel={activeSplitGroupId === group.id}
                                    onPublishSplit={onPublishSplit}
                                  />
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
                            quoteItems={quoteItems}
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

function taskSuppliers(task: BuyerProcurementTask): Record<string, unknown>[] {
  return Array.isArray(task.candidateSuppliers)
    ? task.candidateSuppliers.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

function procurementSupplierCandidate(supplier: ProcurementSupplier): Record<string, unknown> {
  return {
    source: "procurement_supplier_master",
    externalSupplierId: supplier.externalSupplierId ?? null,
    supplierId: supplier.externalSupplierId ?? null,
    supplierCode: supplier.supplierCode,
    supplierName: supplier.supplierName,
    authUserId: supplier.authUserId ?? null,
    supplierAuthUserId: supplier.authUserId ?? null,
    category: supplier.category ?? null,
    region: supplier.region ?? null,
    supplierRank: supplier.supplierRank ?? null,
  };
}

function fallbackSupplierCandidates(suppliers: ProcurementSupplier[]): Record<string, unknown>[] {
  return suppliers
    .filter((supplier) => supplier.isActive && supplier.status !== "inactive")
    .map(procurementSupplierCandidate);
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

function selectedReceiveSite(value: string, receiveSites: BuyerTaskReceiveSiteOption[] = BUYER_RECEIVE_SITE_FALLBACKS) {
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

function supplierMatchesReceiveSite(
  supplier: Record<string, unknown>,
  receiveSite: BuyerReceiveSiteValue,
) {
  const region = normalizeRegion(supplier.region ?? supplier.receiveSiteName ?? supplier.receiveAddressSnapshot);
  if (!region || region === "??" || region === "-") {
    return true;
  }
  return selectedReceiveSite(receiveSite).aliases.some((alias) => region.includes(alias));
}

function suppliersForReceiveSite(
  suppliers: Record<string, unknown>[],
  receiveSite: BuyerReceiveSiteValue,
) {
  const matched = suppliers.filter((supplier) => supplierMatchesReceiveSite(supplier, receiveSite));
  return matched.length > 0 ? matched : suppliers;
}

function taskSupplierPool(
  task: BuyerProcurementTask,
  fallbackSuppliers: ProcurementSupplier[],
  receiveSite: BuyerReceiveSiteValue = "qingdao",
): Record<string, unknown>[] {
  const suppliers = taskSuppliers(task);
  return suppliersForReceiveSite(
    suppliers.length > 0 ? suppliers : fallbackSupplierCandidates(fallbackSuppliers),
    receiveSite,
  );
}

function supplierKey(supplier: Record<string, unknown>, index: number) {
  return String(
    supplier.supplierCode ??
      supplier.externalSupplierId ??
      supplier.supplierId ??
      supplier.partnerId ??
      supplier.supplierName ??
      index,
  );
}

function supplierLabel(supplier: Record<string, unknown>, index: number) {
  const code = plainText(supplier.supplierCode ?? supplier.supplierId ?? supplier.externalSupplierId, "");
  const name = plainText(supplier.supplierName ?? supplier.partnerName ?? supplier.name, `供应商 ${index + 1}`);
  return code ? `${code} / ${name}` : name;
}

function taskSplitGroups(
  task: BuyerProcurementTask,
  suppliers: Record<string, unknown>[] = taskSuppliers(task),
): Record<string, unknown>[] {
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
      suppliers,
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
  fallbackSuppliers,
  receiveSites,
  task,
  onPublish,
}: {
  busy: boolean;
  fallbackSuppliers?: ProcurementSupplier[];
  receiveSites?: BuyerTaskReceiveSiteOption[];
  task: BuyerProcurementTask;
  onPublish: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
}) {
  const details = taskDetails(task);
  const taskCandidateSuppliers = taskSuppliers(task);
  const [receiveSite, setReceiveSite] = useState<BuyerReceiveSiteValue>("qingdao");
  const receiveSiteOption = selectedReceiveSite(receiveSite);
  const suppliers = taskSupplierPool(task, fallbackSuppliers ?? [], receiveSite);
  const supplierSelectionKey = suppliers.map((supplier, index) => supplierKey(supplier, index)).join("|");
  const groups = taskSplitGroups(task, suppliers);
  const [splitMode, setSplitMode] = useState<"current" | "merged">("current");
  const [selectedSupplierKeys, setSelectedSupplierKeys] = useState<Set<string>>(
    () => new Set(suppliers.map((supplier, index) => supplierKey(supplier, index))),
  );
  const groupKeys = groups.map((group, index) => splitGroupKey(group, index)).join("|");
  const [expandedGroupKeys, setExpandedGroupKeys] = useState<Record<string, boolean>>(
    () => Object.fromEntries(groups.map((group, index) => [splitGroupKey(group, index), false])),
  );
  const receiveSiteOptions = receiveSites && receiveSites.length > 0 ? receiveSites : BUYER_RECEIVE_SITE_FALLBACKS;
  const receiveSitesKey = receiveSiteOptions.map((site) => site.value).join("|");
  const groupSelectionKey = groups
    .map((group, index) => `${splitGroupKey(group, index)}:${plainText(group.receiveSiteName)}`)
    .join("|");
  const [groupReceiveSites, setGroupReceiveSites] = useState<Record<string, string>>(
    () => initialGroupReceiveSites(groups, receiveSiteOptions),
  );
  const isPublished = task.status === "inquiry_published";
  const selectedSuppliers = suppliers.filter((supplier, index) =>
    selectedSupplierKeys.has(supplierKey(supplier, index)),
  );
  const canPublish = !isPublished && selectedSuppliers.length > 0 && details.length > 0;
  const activeGroups =
    splitMode === "merged"
      ? [
          {
            groupKey: "group-1",
            groupName: "合并询价分组",
            detailIndexes: details.map((_, index) => index),
            details,
          },
        ]
      : groups;

  const publishGroups = activeGroups.map((group, groupIndex) => {
    return {
      groupKey: group.groupKey ?? `group-${groupIndex + 1}`,
      groupName: group.groupName ?? `拆单分组 ${groupIndex + 1}`,
      detailIndexes: Array.isArray(group.detailIndexes)
        ? group.detailIndexes
        : details.map((_, index) => index),
      details: groupDetailsWithReceiveSite(group, receiveSiteOption),
      suppliers: selectedSuppliers,
      receiveSiteId: receiveSiteOption.receiveSiteId,
      receiveSiteName: receiveSiteOption.label,
      receiveSiteType: receiveSiteOption.receiveSiteType,
      receiveAddressSnapshot: receiveSiteOption.label,
      quoteTtlHours: task.quoteTtlHours,
      replyTimeoutMinutes: task.replyTimeoutMinutes,
    };
  });

  function toggleSupplier(supplier: Record<string, unknown>, index: number) {
    const key = supplierKey(supplier, index);
    setSelectedSupplierKeys((current) => {
      const next = new Set(current);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });
  }

  function toggleGroupExpanded(groupKey: string) {
    setExpandedGroupKeys((current) => ({ ...current, [groupKey]: !(current[groupKey] ?? false) }));
  }

  function selectGroupReceiveSite(groupKey: string, site: string) {
    setGroupReceiveSites((current) => ({ ...current, [groupKey]: site }));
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
      receiveSiteName: receiveSiteOption.label,
      receiveSiteType: receiveSiteOption.receiveSiteType,
      receiveAddressSnapshot: receiveSiteOption.label,
    }));
  }

  useEffect(() => {
    setSelectedSupplierKeys(new Set(suppliers.map((supplier, index) => supplierKey(supplier, index))));
  }, [supplierSelectionKey, task.id]);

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

  useEffect(() => {
    setGroupReceiveSites((current) => {
      const next: Record<string, string> = {};
      for (const [index, group] of groups.entries()) {
        const key = splitGroupKey(group, index);
        const currentValue = current[key];
        next[key] = currentValue && receiveSiteOptions.some((site) => site.value === currentValue)
          ? currentValue
          : receiveSiteValueFromGroup(group, receiveSiteOptions);
      }
      return next;
    });
  }, [groupSelectionKey, receiveSitesKey, task.id]);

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
        <span>
          已选 {selectedSuppliers.length}/{suppliers.length} 家供应商
        </span>
        <span>收货地区 {receiveSiteOption.label}</span>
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
  const [productionUploadType, setProductionUploadType] = useState<ProductionUploadType>("mold_zip");
  const [pendingAttachments, setPendingAttachments] = useState<AttachmentRef[]>([]);
  const [localMessages, setLocalMessages] = useState<ChatMessage[]>([]);
  const [costSheetPreviewsByMessageId, setCostSheetPreviewsByMessageId] = useState<Record<string, CostSheetPreview>>({});
  const [selectedCostSheetPreview, setSelectedCostSheetPreview] = useState<CostSheetPreview | null>(null);
  const [workflowToast, setWorkflowToast] = useState<WorkflowToast | null>(null);
  const [receiveSiteForms, setReceiveSiteForms] = useState<Record<string, ReceiveSiteAssignment>>({});
  const [supplierForm, setSupplierForm] = useState<SupplierResponseInput | null>(null);
  const [workflowSubmitting, setWorkflowSubmitting] = useState(false);
  const [submittingInteractionKey, setSubmittingInteractionKey] = useState<string | null>(null);
  const [submittedInteractionKeys, setSubmittedInteractionKeys] = useState<Set<string>>(() => new Set());
  const [embeddedPreplanModal, setEmbeddedPreplanModal] = useState<EmbeddedPreplanModalState | null>(null);
  const [, setPendingMoldOutsourcePrompt] = useState(false);
  const [, setPendingPartProcessingPartNo] = useState<string | null>(null);
  const [selectedBuyerQuote, setSelectedBuyerQuote] = useState<BuyerQuoteNotification | null>(null);
  const [locallyPublishedBuyerTaskIds, setLocallyPublishedBuyerTaskIds] = useState<Set<string>>(() => new Set());
  const [locallySubmittedBuyerQuoteIds, setLocallySubmittedBuyerQuoteIds] = useState<Set<string>>(() => new Set());
  const [procurementSuppliers, setProcurementSuppliers] = useState<ProcurementSupplier[]>([]);
  const [approvalBootstrapReady, setApprovalBootstrapReady] = useState(false);
  const [moldZipProgress, setMoldZipProgress] = useState<MoldZipProgress | null>(null);
  const [moldZipDisplayPercent, setMoldZipDisplayPercent] = useState(0);
  const [workOrderGenerationPanel, setWorkOrderGenerationPanel] = useState<WorkOrderGenerationPanelState>(
    EMPTY_WORK_ORDER_GENERATION_PANEL,
  );
  const [generatedWorkOrderCard, setGeneratedWorkOrderCard] = useState<GeneratedWorkOrderCardState>(
    EMPTY_GENERATED_WORK_ORDER_CARD,
  );
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const messageStreamRef = useRef<HTMLDivElement | null>(null);
  const moldZipPollTimerRef = useRef<number | null>(null);
  const moldZipProgressAnimationTimerRef = useRef<number | null>(null);
  const moldZipDisplayPercentRef = useRef(0);
  const moldZipCompletionNotifiedRef = useRef("");
  const localMessageSeqRef = useRef(0);
  const localMessagePersistQueueRef = useRef<Promise<void>>(Promise.resolve());
  const pendingMoldOutsourcePromptRef = useRef(false);
  const pendingPartProcessingPartNoRef = useRef<string | null>(null);
  const uiActionHandlerRef = useRef<(action: UIAction) => void>(() => {});
  const [supplierResidentState, setSupplierResidentState] = useState<Record<string, unknown> | null>(null);
  const [purchaseWorkbenchOpen, setPurchaseWorkbenchOpen] = useState(defaultOpenPurchaseWorkbench);
  const [purchaseWorkbenchOrders, setPurchaseWorkbenchOrders] = useState<ProcurementPurchaseOrder[]>([]);
  const [purchaseWorkbenchLoading, setPurchaseWorkbenchLoading] = useState(false);
  const [purchaseWorkbenchSyncedSessionId, setPurchaseWorkbenchSyncedSessionId] = useState("");
  const [purchaseWorkbenchError, setPurchaseWorkbenchError] = useState("");
  const [buyerReceiveSites, setBuyerReceiveSites] = useState<BuyerTaskReceiveSiteOption[]>(
    () => BUYER_RECEIVE_SITE_FALLBACKS,
  );
  const refreshingBuyerTaskIdsRef = useRef<Set<string>>(new Set());
  // 组件只维护输入和上传等临时状态；持久化会话状态从状态存储和
  // 后端事件快照读取。
  const settings = useLocalSettings();
  const router = useRouter();
  const schedulingContext = useMemo(() => schedulingPageContext(sessionState), [sessionState]);
  const outsourceContext = useMemo(() => outsourcePageContext(sessionState), [sessionState]);
  const procurementContext = useMemo(() => procurementPageContext(sessionState), [sessionState]);
  const addSession = useSessionStore((state) => state.addSession);
  const touchSession = useSessionStore((state) => state.touchSession);
  const setPendingLaunch = useSessionStore((state) => state.setPendingLaunch);
  const takePendingLaunch = useSessionStore((state) => state.takePendingLaunch);
  const takePendingConversationFocus = useSessionStore((state) => state.takePendingConversationFocus);
  const setWorkspaceSuggestedActions = useWorkspaceStore((state) => state.setSuggestedActions);
  const clearWorkspaceSuggestedActions = useWorkspaceStore((state) => state.clearSuggestedActions);
  const roleResidentKey = useMemo(() => {
    const activeRole = getRecord(sessionState?.activeRole);
    return normalizeRoleResidentKey(
      sessionState?.roleResidentKey ??
        sessionState?.roleResident ??
        sessionState?.roleContextKey ??
        sessionState?.agent_profile ??
        activeRole?.key,
    );
  }, [sessionState]);
  const routeRoleResidentKey = useMemo(() => {
    if (typeof window === "undefined") {
      return "";
    }
    const params = new URLSearchParams(window.location.search);
    return normalizeRoleResidentKey(params.get("roleResident") ?? params.get("aiRole") ?? params.get("roleKey"));
  }, [sessionId]);
  const effectiveRoleResidentKey = roleResidentKey || routeRoleResidentKey;
  const effectiveSessionState = useMemo(
    () => (supplierResidentState ? { ...(sessionState ?? {}), ...supplierResidentState } : sessionState),
    [sessionState, supplierResidentState],
  );
  const capability = useMemo(() => roleCapabilities(effectiveRoleResidentKey), [effectiveRoleResidentKey]);
  const effectiveRoleLabel = useMemo(() => {
    return (
      getString(effectiveSessionState?.roleResidentLabel) ??
      getString(effectiveSessionState?.roleContextLabel) ??
      getString((getRecord(effectiveSessionState?.roleProfile) ?? {}).label) ??
      null
    );
  }, [effectiveSessionState]);
  const roleWorkbench = useMemo(
    () => roleWorkbenchForRole(effectiveRoleResidentKey, capability as never, effectiveRoleLabel),
    [capability, effectiveRoleLabel, effectiveRoleResidentKey],
  );
  const designUploadEnabled = capability.designUpload;
  const moldZipUploadEnabled = capability.moldZipUpload === true;
  const outsourceConversationEnabled = isOutsourceConversationRole(effectiveRoleResidentKey);
  const workOrderGenerationEnabled = capability.workOrderGeneration === true;
  const schedulingInlineToolsEnabled = isSchedulingConversationRole(effectiveRoleResidentKey);
  const moldZipImportRunning = Boolean(
    moldZipProgress?.taskId && !isMoldZipImportFinished(moldZipProgress.status),
  );
  const stateMoldZipImport = useMemo(
    () => getRecord(sessionState?.production_mold_zip_import),
    [sessionState],
  );
  const stateWorkOrderGeneration = useMemo(
    () => getRecord(sessionState?.production_work_order_generation),
    [sessionState],
  );
  const approvalProfile = capability.approvalProfile;
  const approvalBootstrapEnabled = approvalProfile !== null;
  const canShowPurchaseWorkbench = canUsePurchaseWorkbench(
    effectiveRoleResidentKey,
    capability,
    approvalProfile,
  );
  const procurementExceptionReportEnabled =
    !outsourceConversationEnabled &&
    !schedulingInlineToolsEnabled &&
    (capability.buyerTasks === true || approvalProfile === "purchase_manager" || canShowPurchaseWorkbench);
  const approvalBootstrapRef = useRef("");
  const approvalDetailOpenAfterSeqRef = useRef<number | null>(null);
  const approvalInbox = useMemo(
    () => currentApprovalInbox(effectiveSessionState, approvalProfile),
    [approvalProfile, effectiveSessionState],
  );
  function setPendingMoldOutsourcePromptValue(next: boolean) {
    pendingMoldOutsourcePromptRef.current = next;
    writeStoredMoldOutsourcePrompt(sessionId, next);
    setPendingMoldOutsourcePrompt(next);
  }

  function setPendingPartProcessingPartNoValue(next: string | null) {
    const normalized = next?.trim().toUpperCase() || null;
    pendingPartProcessingPartNoRef.current = normalized;
    writeStoredPartProcessingPrompt(sessionId, normalized);
    setPendingPartProcessingPartNo(normalized);
  }

  const latestEventSeq = useMemo(
    () => events.reduce((maxSeq, event) => Math.max(maxSeq, event.seq), 0),
    [events],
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
          setPurchaseWorkbenchSyncedSessionId(sessionId);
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
        });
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
    const eventIds = new Set(eventMessages.map((message) => message.id));
    const pendingLocalMessages = localMessages.filter((message) => !eventIds.has(message.id));
    return compactApprovalMessages(removeStaleSendFailureMessages([...eventMessages, ...pendingLocalMessages]));
  }, [events, localMessages, settings]);
  const messagesRef = useRef<ChatMessage[]>([]);
  useEffect(() => {
    messagesRef.current = messages;
  }, [messages]);
  const completedDesignImportKeys = useMemo(
    () => completedDesignImportIdempotencyKeys(events, sessionState),
    [events, sessionState],
  );
  const designUploadPreviews = useMemo(
    () => designUploadPreviewMap(events, effectiveSessionState),
    [events, effectiveSessionState],
  );
  const receiveSiteGroups = useMemo(() => latestReceiveSitePrompt(events), [events]);
  const supplierPrompt = useMemo(() => latestSupplierPrompt(events), [events]);
  const supplierOrderSession = useMemo(
    () => getSupplierOrderSession(sessionState),
    [sessionState],
  );
  const supplierOrderTimelineItems = useMemo(
    () => getSupplierResidentOrderTimelineItems(sessionState, events),
    [events, sessionState],
  );
  const supplierExceptionSubmittedOrderIds = useMemo(() => {
    const ids = new Set<string>();
    const collect = (order: ProcurementOrderAssignment | null | undefined) => {
      if (order?.id && isSupplierExceptionReportedStatus(order.status)) {
        ids.add(order.id);
      }
    };
    collect(supplierOrderSession);
    supplierOrderTimelineItems.forEach((item) => collect(item.order));
    return ids;
  }, [supplierOrderSession, supplierOrderTimelineItems]);
  const allBuyerQuoteTimelineItems = useMemo(
    () =>
      getBuyerQuoteTimelineItems(sessionState, events).filter(
        (item) => !locallySubmittedBuyerQuoteIds.has(item.id),
      ),
    [events, locallySubmittedBuyerQuoteIds, sessionState],
  );
  const buyerQuoteTimelineItems = useMemo(
    () =>
      allBuyerQuoteTimelineItems.filter((item) =>
        canSubmitBuyerQuoteForCurrentOrders(item.notification, purchaseWorkbenchOrders),
      ),
    [allBuyerQuoteTimelineItems, purchaseWorkbenchOrders],
  );
  const buyerTaskTimelineItems = useMemo(
    () =>
      getBuyerProcurementTaskTimelineItems(sessionState).filter(
        (item) => !locallyPublishedBuyerTaskIds.has(item.id),
      ),
    [locallyPublishedBuyerTaskIds, sessionState],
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
        todoOnly && canShowPurchaseWorkbench ? [] : buyerQuoteTimelineItems,
        [],
      ),
    [buyerQuoteTimelineItems, canShowPurchaseWorkbench, messages, supplierOrderSession, supplierOrderTimelineItems, todoOnly],
  );
  const visibleTimelineItems = useMemo(
    () => {
      if (!todoOnly) {
        return timelineItems;
      }
      const approvalDetailOpenAfterSeq = approvalDetailOpenAfterSeqRef.current;
      return timelineItems.filter((item) => {
        if (item.kind !== "message") {
          return true;
        }
        return (
          approvalDetailOpenAfterSeq !== null &&
          isSilentApprovalDetailMessage(item.message) &&
          (item.message.seq ?? 0) > approvalDetailOpenAfterSeq
        );
      });
    },
    [timelineItems, todoOnly],
  );
  const showRoleSessionContext = Boolean(effectiveRoleResidentKey);
  const showRoleFeatureLabels = !todoOnly && roleWorkbench.featureLabels.length > 0;
  const showApprovalInboxPanel = Boolean(
    approvalInbox && approvalBootstrapReady && (!todoOnly || approvalInbox.rows.length > 0),
  );

  const activeSuggestions = useMemo(() => latestSuggestedQuestionActions(messages), [messages]);

  uiActionHandlerRef.current = handleUiActionClick;

  useEffect(() => {
    setWorkspaceSuggestedActions(activeSuggestions, (action) => uiActionHandlerRef.current(action));
    return () => {
      clearWorkspaceSuggestedActions();
    };
  }, [activeSuggestions, clearWorkspaceSuggestedActions, setWorkspaceSuggestedActions]);

  const moldZipCardAnchorKey = useMemo(() => {
    if (!moldZipProgress || !isMoldZipImportFinished(moldZipProgress.status)) {
      return null;
    }
    let anchorKey: string | null = null;
    for (const item of timelineItems) {
      if (item.kind === "message" && item.message.role === "assistant" && item.message.meta === "模具ZIP导入") {
        anchorKey = item.key;
      }
    }
    return anchorKey;
  }, [moldZipProgress, timelineItems]);
  const workOrderGenerationAnchorKey = useMemo(() => {
    if (!workOrderGenerationPanel.visible) {
      return null;
    }
    const explicitKey = workOrderGenerationPanel.anchorMessageId
      ? `message:${workOrderGenerationPanel.anchorMessageId}`
      : null;
    if (explicitKey && timelineItems.some((item) => item.key === explicitKey)) {
      return explicitKey;
    }
    let fallbackKey: string | null = null;
    for (const item of timelineItems) {
      if (
        item.kind === "message" &&
        item.message.role === "assistant" &&
        item.message.meta === "生产工单" &&
        /(可下工单零件|下方卡片展示|批量下达)/.test(item.message.content)
      ) {
        fallbackKey = item.key;
      }
    }
    return fallbackKey;
  }, [timelineItems, workOrderGenerationPanel.anchorMessageId, workOrderGenerationPanel.visible]);
  const generatedWorkOrderAnchorKey = useMemo(() => {
    if (!generatedWorkOrderCard.visible) {
      return null;
    }
    const explicitKey = generatedWorkOrderCard.anchorMessageId
      ? `message:${generatedWorkOrderCard.anchorMessageId}`
      : null;
    if (explicitKey && timelineItems.some((item) => item.key === explicitKey)) {
      return explicitKey;
    }
    let fallbackKey: string | null = null;
    for (const item of timelineItems) {
      if (
        item.kind === "message" &&
        item.message.role === "assistant" &&
        item.message.meta === "生产工单" &&
        /(已下达生产工单|本次工单|下方卡片)/.test(item.message.content)
      ) {
        fallbackKey = item.key;
      }
    }
    return fallbackKey;
  }, [generatedWorkOrderCard.anchorMessageId, generatedWorkOrderCard.visible, timelineItems]);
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
    const moldZipKey = moldZipProgress
      ? `${moldZipProgress.taskId ?? ""}:${moldZipProgress.status}:${moldZipProgress.currentStage ?? ""}:${
          moldZipProgress.currentPartNo ?? ""
        }:${moldZipProgress.processedPartCount}:${moldZipProgress.successPartCount}:${
          moldZipProgress.failedPartCount
        }:${moldZipProgress.errorSummary ?? ""}`
      : "";
    const workOrderKey = workOrderGenerationPanel.visible
      ? `${workOrderGenerationPanel.loading ? "1" : "0"}:${workOrderGenerationPanel.submitting ? "1" : "0"}:${
          workOrderGenerationPanel.candidates.length
        }:${workOrderGenerationPanel.selectedPartIds.join(",")}:${workOrderGenerationPanel.error ?? ""}:${
          workOrderGenerationPanel.result ? "result" : ""
        }`
      : "";
    const generatedWorkOrderKey = generatedWorkOrderCard.visible
      ? `${workOrderGenerateCount(
          generatedWorkOrderCard.result,
          "generatedWorkOrderCount",
          "generated_work_order_count",
        )}:${workOrderNumbersFromResult(generatedWorkOrderCard.result).join(",")}`
      : "";
    const costSheetKey = Object.keys(costSheetPreviewsByMessageId)
      .map((key) => {
        const preview = costSheetPreviewsByMessageId[key];
        return `${key}:${preview.fileName}:${preview.sheets.length}`;
      })
      .join("|");
    return `${messageKey}::${orderKey}::${buyerQuoteKey}::${buyerTaskKey}::${moldZipKey}::${workOrderKey}::${generatedWorkOrderKey}::${costSheetKey}`;
  }, [
    buyerQuoteTimelineItems,
    buyerTaskTimelineItems,
    costSheetPreviewsByMessageId,
    generatedWorkOrderCard,
    messages,
    moldZipProgress,
    supplierOrderSession,
    supplierOrderTimelineItems,
    workOrderGenerationPanel,
  ]);

  function appendLocalMessage(
    role: "assistant" | "user",
    content: string,
    meta?: string,
    widgets?: MessageWidget[],
    interaction?: InteractionRequest,
    uiActions?: UIAction[],
  ) {
    const optimisticSeq = Math.max(localMessageSeqRef.current, latestEventSeq) + 1;
    localMessageSeqRef.current = optimisticSeq;
    const message: ChatMessage = {
      id: localMessageId(role),
      seq: optimisticSeq,
      role,
      content,
      meta,
      widgets: role === "assistant" && widgets && widgets.length > 0 ? widgets : undefined,
      interaction: role === "assistant" ? interaction : undefined,
      uiActions: role === "assistant" && uiActions && uiActions.length > 0 ? uiActions : undefined,
    };
    setLocalMessages((current) => [...current, message]);
    const persistTask = localMessagePersistQueueRef.current.then(() => persistLocalSessionMessage(sessionId, message));
    localMessagePersistQueueRef.current = persistTask.then(
      () => undefined,
      () => undefined,
    );
    void persistTask
      .then((event) => {
        localMessageSeqRef.current = Math.max(localMessageSeqRef.current, event.seq);
        setLocalMessages((current) =>
          current.map((item) => (item.id === message.id ? { ...item, seq: event.seq } : item)),
        );
        touchSession(sessionId);
      })
      .catch(() => undefined);
    return message.id;
  }

  function appendLocalAssistantMessage(
    content: string,
    meta: string,
    widgets?: MessageWidget[],
    interaction?: InteractionRequest,
    uiActions?: UIAction[],
  ) {
    return appendLocalMessage("assistant", content, meta, widgets, interaction, uiActions);
  }

  // ===== Agent 通知轮询：把加工商报价/接单/催单回复同步到对话窗口 =====
  function markInteractionSubmitted(interactionKey: string) {
    setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
    setLocalMessages((current) =>
      current.map((message) => {
        if (!message.interaction || interactionIdentity(message.interaction) !== interactionKey) {
          return message;
        }
        return {
          ...message,
          interaction: {
            ...message.interaction,
            values: {
              ...(getRecord(message.interaction.values) ?? {}),
              submitted: true,
            },
          },
        };
      }),
    );
  }

  function notificationToUiActions(notification: AgentNotification): UIAction[] {
    const rawActions = notification.payload?.uiActions;
    if (Array.isArray(rawActions) && rawActions.length > 0) {
      return rawActions.filter((a): a is UIAction => {
        if (!a || typeof a !== "object") return false;
        const obj = a as Record<string, unknown>;
        if (obj.actionType === ERP_PAGE_OPEN_ACTION) {
          return typeof obj.routePath === "string" && typeof obj.title === "string";
        }
        if (obj.actionType === CONVERSATION_FOCUS_ACTION) {
          return typeof obj.title === "string";
        }
        return typeof obj.actionType === "string" && typeof obj.title === "string";
      }) as UIAction[];
    }
    // 兜底：根据通知类型构造一个查看类按钮
    const orderNo =
      (notification.payload?.orderNo as string | undefined) ??
      (notification.payload?.projectNo as string | undefined) ??
      "";
    const orderId = notification.payload?.orderId;
    if (orderNo || orderId) {
      const routeQuery = { from: "agent", autoOpen: "1" };
      if (orderNo) {
        routeQuery.orderNo = orderNo;
      }
      if (orderId) {
        routeQuery.order_id = String(orderId);
      }
      return [
        {
          id: `notify-${notification.id}`,
          title: orderNo ? `查看 ${orderNo}` : "查看工单",
          description: notification.title,
          actionType: ERP_PAGE_OPEN_ACTION,
          routePath: "/outsource/order",
          routeQuery,
          prompt: orderNo ? `${orderNo} 进度怎么样` : undefined,
          riskLevel: "low",
        },
      ];
    }
    const projectNo =
      (notification.payload?.projectNo as string | undefined) ??
      (notification.payload?.projectId as string | undefined) ??
      "";
    const prompt = projectNo ? `${projectNo} 查看报价` : "查看报价";
    return [
      {
        id: `notify-${notification.id}`,
        title: "查看报价",
        description: notification.title,
        actionType: SUGGESTED_QUESTION_ACTION,
        prompt,
        riskLevel: "low",
      },
    ];
  }

  function deriveErpNavigateFromSuggestedAction(action: UIAction): UIAction | null {
    if (action.actionType !== SUGGESTED_QUESTION_ACTION) {
      return null;
    }
    const prompt = uiActionPrompt(action) || getString(action.title) || "";
    return buildOutsourceNavigateFromPrompt(prompt);
  }

  function requestErpNavigation(action: UIAction) {
    if (typeof window === "undefined" || !window.parent || window.parent === window) {
      return false;
    }
    const routePath = normalizeOutsourceRoutePath(getString(action.routePath) || "");
    if (!routePath) {
      return false;
    }
    const routeQuery =
      action.routeQuery && typeof action.routeQuery === "object"
        ? action.routeQuery
        : {};
    window.parent.postMessage(
      {
        type: "agent.erpNavigate",
        routePath,
        routeQuery,
      },
      window.location.origin,
    );
    return true;
  }

  function agentNotificationMessageId(notificationId: number) {
    return `assistant:agent-notify:${notificationId}`;
  }

  function scrollToConversationMessage(messageId: string) {
    const stream = messageStreamRef.current;
    if (!stream || !messageId) {
      return false;
    }
    const target = stream.querySelector(`[data-message-id="${messageId}"]`);
    if (!(target instanceof HTMLElement)) {
      return false;
    }
    target.scrollIntoView({ behavior: "smooth", block: "center" });
    target.classList.add("is-conversation-focus");
    window.setTimeout(() => {
      target.classList.remove("is-conversation-focus");
    }, 2200);
    return true;
  }

  function applyConversationFocus(messageId: string, prompt?: string) {
    const focused = scrollToConversationMessage(messageId);
    if (prompt && prompt.trim()) {
      queuePreparedMessage(prompt.trim());
    }
    return focused;
  }

  function currentRoleSessionPath(targetSessionId: string) {
    const path = withEmbeddedErpParams(`/session/${targetSessionId}`);
    if (typeof window === "undefined" || !effectiveRoleResidentKey) {
      return path;
    }
    const url = new URL(path, window.location.origin);
    url.searchParams.set("roleResident", effectiveRoleResidentKey);
    if (effectiveRoleLabel) {
      url.searchParams.set("roleLabel", effectiveRoleLabel);
    }
    const roleTitle =
      getString(effectiveSessionState?.roleResidentTitle) ??
      getString(effectiveSessionState?.roleContextTitle) ??
      null;
    if (roleTitle) {
      url.searchParams.set("roleTitle", roleTitle);
    }
    return `${url.pathname}${url.search}${url.hash}`;
  }

  async function openTodoInputInChat(cleanContent: string, attachments: AttachmentRef[]) {
    if (busy) {
      return;
    }
    setBusy(true);
    try {
      const session = await createSession(
        cleanContent,
        effectiveRoleResidentKey
          ? {
              roleContextKey: effectiveRoleResidentKey,
              roleContextLabel: effectiveRoleLabel,
              roleContextTitle:
                getString(effectiveSessionState?.roleResidentTitle) ??
                getString(effectiveSessionState?.roleContextTitle) ??
                undefined,
            }
          : {},
      );
      addSession({
        sessionId: session.session_id,
        title: session.title ?? cleanContent,
        roleResidentKey: effectiveRoleResidentKey || undefined,
        conversationKind: "chat",
        updatedAt: session.updatedAt ?? session.createdAt ?? new Date().toISOString(),
      });
      setPendingLaunch(session.session_id, { content: cleanContent, attachments });
      setPendingAttachments([]);
      router.push(currentRoleSessionPath(session.session_id));
    } catch (error) {
      appendLocalAssistantMessage(
        error instanceof Error ? error.message : "普通会话创建失败。",
        "会话创建",
      );
    } finally {
      setBusy(false);
    }
  }

  async function persistAgentNotificationMessage(
    notification: AgentNotification,
    uiActions: UIAction[],
  ): Promise<boolean> {
    const messageId = agentNotificationMessageId(notification.id);
    if (messagesRef.current.some((message) => message.id === messageId)) {
      return true;
    }
    const content = notification.message || notification.title || "收到一条新通知";
    const optimisticSeq = Math.max(localMessageSeqRef.current, latestEventSeq) + 1;
    localMessageSeqRef.current = optimisticSeq;
    const message: ChatMessage = {
      id: messageId,
      seq: optimisticSeq,
      role: "assistant",
      content,
      meta: "系统通知",
      uiActions: uiActions.length > 0 ? uiActions : undefined,
    };
    setLocalMessages((current) => {
      if (current.some((item) => item.id === messageId)) {
        return current;
      }
      return [...current, message];
    });
    try {
      const event = await persistLocalSessionMessage(sessionId, message);
      localMessageSeqRef.current = Math.max(localMessageSeqRef.current, event.seq);
      setLocalMessages((current) =>
        current.map((item) => (item.id === messageId ? { ...item, seq: event.seq } : item)),
      );
      touchSession(sessionId);
      return true;
    } catch (error) {
      if (typeof window !== "undefined") {
        console.warn("[SessionConversation] persist agent notification failed:", error);
      }
      return false;
    }
  }

  async function handleAgentNotifications(notifications: AgentNotification[]) {
    let allOk = true;
    for (const notification of notifications) {
      const ok = await persistAgentNotificationMessage(
        notification,
        notificationToUiActions(notification),
      );
      if (!ok) {
        allOk = false;
      }
    }
    return allOk;
  }

  useAgentNotifications({
    enabled: true,
    pollIntervalMs: 10_000,
    onNewNotifications: handleAgentNotifications,
  });

  function parsePreplanDateTime(value: string | null | undefined): Date | null {
    const text = String(value ?? "").trim();
    if (!text || text === "-") {
      return null;
    }
    const normalized = text.includes("T") ? text : text.replace(" ", "T");
    const date = new Date(normalized);
    return Number.isNaN(date.getTime()) ? null : date;
  }

  function formatPreplanDateTime(value: string | null | undefined) {
    const text = String(value ?? "").trim();
    if (!text || text === "-") {
      return "-";
    }
    const date = parsePreplanDateTime(text);
    if (!date) {
      return text.replace("T", " ").replace(/([+-]\d{2}:?\d{2}|Z)$/i, "").trim();
    }
    const currentYear = new Date().getFullYear();
    const options: Intl.DateTimeFormatOptions = {
      timeZone: "Asia/Shanghai",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    };
    if (date.getFullYear() !== currentYear) {
      options.year = "numeric";
    }
    return new Intl.DateTimeFormat("zh-CN", options).format(date).replace(/\//g, "-");
  }

  function formatPreplanFullMinute(value: string | null | undefined) {
    const text = String(value ?? "").trim();
    if (!text || text === "-") {
      return "-";
    }
    const date = parsePreplanDateTime(text);
    if (!date) {
      const match = text.replace("T", " ").match(/^(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})/);
      return match ? `${match[1]} ${match[2]}` : text.replace("T", " ").replace(/([+-]\d{2}:?\d{2}|Z)$/i, "").trim();
    }
    return new Intl.DateTimeFormat("zh-CN", {
      timeZone: "Asia/Shanghai",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    })
      .format(date)
      .replace(/\//g, "-");
  }

  function formatPreplanTimeRange(start: string | null | undefined, end: string | null | undefined) {
    const startText = formatPreplanDateTime(start);
    const endText = formatPreplanDateTime(end);
    if (startText === "-" && endText === "-") {
      return "未返回完整时间窗";
    }
    if (startText === "-") {
      return endText;
    }
    if (endText === "-") {
      return startText;
    }
    const [startDay, startTime] = startText.split(" ");
    const [endDay, endTime] = endText.split(" ");
    if (startDay && endDay && startDay === endDay && startTime && endTime) {
      return `${startDay} ${startTime} ~ ${endTime}`;
    }
    return `${startText} ~ ${endText}`;
  }

  function formatPreplanDuration(start: string | null | undefined, end: string | null | undefined) {
    const startDate = parsePreplanDateTime(start);
    const endDate = parsePreplanDateTime(end);
    if (!startDate || !endDate) {
      return "-";
    }
    const minutes = Math.max(0, Math.round((endDate.getTime() - startDate.getTime()) / 60000));
    if (minutes < 60) {
      return `${minutes} 分钟`;
    }
    const hours = minutes / 60;
    return `${Number.isInteger(hours) ? hours : hours.toFixed(1)} 小时`;
  }

  function formatRiskLevel(value: string | null | undefined) {
    const normalized = String(value ?? "").trim().toLowerCase();
    if (normalized === "high") {
      return "高";
    }
    if (normalized === "medium") {
      return "中";
    }
    if (normalized === "low") {
      return "低";
    }
    return value || "-";
  }

  function buildEmbeddedPreplanWidget(result: EmbeddedPreplanRunResult, order: string | null): MessageWidget {
    const displayRows = result.rows.slice(0, 20).map((row) => ({
      sequence: row.sequence,
      order: row.order ?? "-",
      mold: row.mold,
      part: row.part,
      operation: row.process && row.process !== "-" ? row.process : row.operation,
      faceDetail: row.faceDetail,
      resource: row.resource,
      start: formatPreplanDateTime(row.start),
      end: formatPreplanDateTime(row.end),
      delay: row.delay,
      latestMaterial: formatPreplanDateTime(row.latestMaterial),
      outsource: row.outsource,
      risk: formatRiskLevel(row.risk),
    }));
    const supplierSummary = result.outsourceSupplierError
      ? `候选加载失败：${result.outsourceSupplierError}`
      : result.outsourceSupplierCandidates.length
        ? `已返回 ${result.outsourceSupplierCandidates.length} 个候选`
        : "未返回候选";
    const outsourceDisplayRows = result.outsourceRows.slice(0, 10).map((row) => ({
      ...row,
      supplierSummary,
      windowStart: formatPreplanFullMinute(row.windowStart),
      windowEnd: formatPreplanFullMinute(row.windowEnd),
      window: row.window.includes("~")
        ? formatPreplanTimeRange(...(row.window.split("~").map((item) => item.trim()) as [string, string]))
        : formatPreplanDateTime(row.window),
    }));
    const supplierRows = result.outsourceSupplierCandidates.slice(0, 20).map((supplier, index) => ({
      sequence: index + 1,
      code: supplier.code || "-",
      name: supplier.name,
      type: supplier.type === "outsource" ? "委外加工商" : "供应商",
    }));
    const title = order ? `${order} 预排产方案` : "全部工单预排产方案";
    const modeText = result.usedModes.length
      ? result.usedModes.map((mode) => (mode === "forward" ? "正排" : "倒排")).join("、")
      : "自动";
    return {
      id: `embedded-scheduling-preplan-${result.lastSessionId ?? Date.now()}`,
      type: "scheduling.preplan.preview",
      title,
      subtitle: "management-system 内嵌排产通道返回的预排产结果",
      badges: ["预排产", modeText],
      stats: [
        ...(result.lastSessionId ? [{ label: "会话", value: result.lastSessionId }] : []),
        { label: "成功工单", value: result.successCount },
        { label: "失败工单", value: result.failureCount },
        { label: "工序数", value: result.taskCount },
        { label: "完成时间", value: formatPreplanDateTime(result.expectedFinish) },
        { label: "风险", value: formatRiskLevel(result.riskLevel) },
        { label: "委外工序", value: result.outsourceOperationCount },
        { label: "额外建议", value: result.outsourceSuggestionCount },
        { label: "候选供应商", value: result.outsourceSupplierCandidates.length },
      ],
      sections: [
        {
          title: "工序安排",
          columns: [
            { key: "sequence", label: "序号" },
            { key: "order", label: "工单号" },
            { key: "mold", label: "模具号" },
            { key: "part", label: "零件号" },
            { key: "operation", label: "工序" },
            { key: "faceDetail", label: "面别明细" },
            { key: "resource", label: "设备" },
            { key: "start", label: "开始" },
            { key: "end", label: "结束" },
            { key: "delay", label: "延期(h)" },
            { key: "latestMaterial", label: "最晚到料" },
            { key: "outsource", label: "委外判断" },
            { key: "risk", label: "风险" },
          ],
          rows: displayRows,
          total: result.taskCount,
          unit: "道",
          truncated: result.taskCount > displayRows.length,
          emptyText: "暂无预排工序",
        },
        {
          title: "委外判断",
          columns: [
            { key: "target", label: "目标" },
            { key: "resource", label: "设备/资源" },
            { key: "windowStart", label: "开始时间" },
            { key: "windowEnd", label: "结束时间" },
            { key: "supplierSummary", label: "候选供应商" },
            { key: "delayBefore", label: "委外前延期(h)" },
            { key: "delayAfter", label: "委外后延期(h)" },
            { key: "gain", label: "收益(h)" },
            { key: "reason", label: "原因" },
          ],
          rows: outsourceDisplayRows,
          total: result.outsourceRows.length,
          unit: "条",
          truncated: result.outsourceRows.length > 10,
          emptyText: "本次预排没有委外工序或额外委外建议",
        },
        {
          title: "候选供应商",
          columns: [
            { key: "sequence", label: "序号" },
            { key: "code", label: "编码" },
            { key: "name", label: "名称" },
            { key: "type", label: "类型" },
          ],
          rows: supplierRows,
          total: result.outsourceSupplierCandidates.length,
          unit: "个",
          truncated: result.outsourceSupplierCandidates.length > supplierRows.length,
          emptyText: result.outsourceSupplierError ?? "排产服务未返回候选供应商",
        },
      ],
    };
  }

  function buildEmbeddedPreplanInteraction(
    result: EmbeddedPreplanRunResult,
    order: string | null,
    widget: MessageWidget,
  ): InteractionRequest {
    const sessionId = result.lastSessionId ?? "";
    const operationSection = widget.sections?.find((section) => section.title === "工序安排") ?? null;
    const outsourceSection = widget.sections?.find((section) => section.title === "委外判断") ?? null;
    const supplierSection = widget.sections?.find((section) => section.title === "候选供应商") ?? null;
    const timelineRows = result.rows
      .slice()
      .sort((left, right) => {
        const leftTime = parsePreplanDateTime(left.start)?.getTime() ?? Number.MAX_SAFE_INTEGER;
        const rightTime = parsePreplanDateTime(right.start)?.getTime() ?? Number.MAX_SAFE_INTEGER;
        return leftTime - rightTime;
      })
      .slice(0, 40)
      .map((row, index) => ({
        slot: index + 1,
        timeWindow: formatPreplanTimeRange(row.start, row.end),
        duration: formatPreplanDuration(row.start, row.end),
        order: row.order ?? "-",
        mold: row.mold,
        part: row.part,
        operation: row.process && row.process !== "-" ? row.process : row.operation,
        faceDetail: row.faceDetail,
        resource: row.resource,
        outsource: row.outsource,
      }));
    const timelineSection = {
      title: "预排时间线",
      columns: [
        { key: "slot", label: "时间序" },
        { key: "timeWindow", label: "时间段" },
        { key: "duration", label: "耗时" },
        { key: "order", label: "工单号" },
        { key: "mold", label: "模具号" },
        { key: "part", label: "零件号" },
        { key: "operation", label: "工序" },
        { key: "faceDetail", label: "面别明细" },
        { key: "resource", label: "设备/资源" },
        { key: "outsource", label: "委外判断" },
      ],
      rows: timelineRows,
      total: result.taskCount,
      unit: "道",
      truncated: result.taskCount > timelineRows.length,
      emptyText: "暂无预排时间线",
    };
    return {
      id: `embedded-preplan-open-${sessionId || Date.now()}`,
      type: "approval",
      actionType: "embedded.preplan.open",
      title: "预排结果操作",
      message: "预排产只做分析预案，不写入正式排产；可在对话内查看明细。",
      riskLevel: "low",
      values: {
        sessionId,
        order,
        requestedOrders: result.requestedOrders,
        preplanRows: result.rows.map((row) => ({
          order: row.order,
          mold: row.mold,
          part: row.part,
        })),
        title: widget.title ?? (order ? `${order} 预排产方案` : "预排产方案"),
        stats: widget.stats ?? [],
        operationSection,
        timelineSection,
        outsourceSection,
        supplierSection,
        outsourceRows: result.outsourceRows,
        supplierCandidates: result.outsourceSupplierCandidates,
        supplierError: result.outsourceSupplierError,
      },
      options: [
        { label: "查看工序明细", value: "operations", description: "在对话内查看完整预排工序、设备和风险" },
        { label: "查看时间线", value: "timeline", description: "按开始/结束时间查看预排落点" },
        { label: "转正式排产", value: "formalSchedule", description: "确认无误后提交正式排产" },
        ...(result.outsourceRows.length > 0
          ? [
              { label: "查看委外判断", value: "outsource", description: "在对话内查看委外工序、原因和候选" },
              { label: "选择委外处理", value: "outsourceChoice", description: "记录选择后进入委外确认，确认前不写入" },
            ]
          : []),
      ],
    };
  }

  function embeddedPreplanAnalysisMessage(result: EmbeddedPreplanRunResult, order: string | null) {
    const scopeText = order ? `工单 ${order}` : `全部 ${result.requestedOrders.length} 个工单`;
    const modeText = result.usedModes.length
      ? result.usedModes.map((mode) => (mode === "forward" ? "正排" : "倒排")).join("、")
      : "自动";
    const resourcesText = result.resources.length ? result.resources.slice(0, 8).join("、") : "未返回设备分配";
    const moreResourcesText = result.resources.length > 8 ? `等 ${result.resources.length} 个资源` : "";
    const windowText = formatPreplanTimeRange(result.earliestStart, result.expectedFinish);
    const riskItems = [
      result.riskLevel ? `风险 ${formatRiskLevel(result.riskLevel)}` : null,
      result.delayedCount !== null ? `延期工序 ${result.delayedCount}` : null,
      result.unscheduledCount !== null ? `未排工序 ${result.unscheduledCount}` : null,
      result.latestMaterialTime ? `最晚到料 ${formatPreplanDateTime(result.latestMaterialTime)}` : null,
      result.latestStartTime ? `最晚/最早开工 ${formatPreplanDateTime(result.latestStartTime)}` : null,
    ].filter(Boolean);
    const outsourceText = result.outsourceOperationCount
      ? `已有 ${result.outsourceOperationCount} 道工序排到委外；额外委外优化建议 ${result.outsourceSuggestionCount} 条。`
      : result.outsourceSuggestionCount
        ? `有 ${result.outsourceSuggestionCount} 条额外委外建议，优先看卡片里的“委外判断”表。`
        : "暂无委外工序，也没有额外委外建议。";
    const failureText = result.failureCount
      ? `\n失败：${result.failureCount} 个。${result.failures
          .slice(0, 3)
          .map((item) => `${item.order}: ${item.error}`)
          .join("；")}${result.failures.length > 3 ? "；..." : ""}`
      : "";
    return [
      `已通过 management-system 内嵌排产通道生成${scopeText}的预排分析。`,
      `模式：${modeText}；成功 ${result.successCount} 个，失败 ${result.failureCount} 个；共排出 ${result.taskCount} 道工序。`,
      `排程落点：${windowText}；设备/资源：${resourcesText}${moreResourcesText}。`,
      `风险判断：${riskItems.length ? riskItems.join("；") : "未返回风险摘要"}。`,
      `委外判断：${outsourceText}`,
      `预排会话：${result.lastSessionId ?? "-"}。${failureText}`,
    ].join("\n");
  }

  function embeddedPreplanFollowupMessage(result: EmbeddedPreplanRunResult, order: string | null) {
    const hasOutsourceSuggestions =
      result.outsourceRows.length > 0 || result.outsourceSuggestionCount > 0 || result.outsourceOperationCount > 0;
    if (!order && hasOutsourceSuggestions) {
      return "全部工单预排产完成，下一步建议查看[委外建议](agent-action:embedded-preplan-outsource)。";
    }
    const scopeText = order ? `${order} 预排产完成` : "全部工单预排产完成";
    if (hasOutsourceSuggestions) {
      return `${scopeText}，下一步建议查看[委外建议](agent-action:embedded-preplan-outsource)。`;
    }
    return `${scopeText}，当前没有返回委外建议。`;
  }

  function embeddedPreplanFollowupActions(result: EmbeddedPreplanRunResult): UIAction[] {
    if (result.outsourceRows.length === 0 && result.outsourceSuggestionCount === 0 && result.outsourceOperationCount === 0) {
      return [];
    }
    const prompt = result.lastSessionId
      ? `查看预排产会话 ${result.lastSessionId} 的委外建议`
      : "查看刚才预排产方案里的委外建议";
    return [
      {
        id: "embedded-preplan-outsource",
        title: "查看委外建议",
        description: "直接展开最近一次预排产结果里的委外建议",
        actionType: "embedded.preplan.outsource_suggestions.open",
        completeBeforeOpenInteractionType: "embedded.preplan.open",
        prompt,
        riskLevel: "low",
      },
      suggestedQuestionAction("查看委外建议", prompt),
    ];
  }

  function runEmbeddedPreplanFromChat(content: string) {
    const cleanContent = content.trim();
    if (!cleanContent || busy) {
      return;
    }
    const orders = extractSchedulingOrdersFromText(cleanContent);
    const order = orders.length === 1 ? orders[0] : null;
    const scheduleMode = extractSchedulingModeFromText(cleanContent);
    appendLocalMessage("user", cleanContent);
    setBusy(true);
    void runEmbeddedPreplanPreview({
      orders: orders.length ? orders : undefined,
      scheduleMode,
      materialStatus: "unknown",
    })
      .then((result) => {
        const widgets = [buildEmbeddedPreplanWidget(result, order)];
        const interaction = buildEmbeddedPreplanInteraction(result, order, widgets[0]);
        appendLocalAssistantMessage(
          embeddedPreplanAnalysisMessage(result, order),
          "内嵌预排产",
          widgets,
          interaction,
        );
        appendLocalAssistantMessage(
          embeddedPreplanFollowupMessage(result, order),
          "下一步建议",
          undefined,
          undefined,
          embeddedPreplanFollowupActions(result),
        );
        setPendingAttachments([]);
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "内嵌预排产请求失败。",
          "内嵌预排产",
        );
      })
      .finally(() => setBusy(false));
  }

  function partProcessingValue(row: Record<string, unknown>, keys: string[]) {
    for (const key of keys) {
      const value = row[key];
      const textValue = getString(value);
      if (textValue) {
        return value;
      }
      const numberValue = getNumberLike(value);
      if (numberValue !== null) {
        return numberValue;
      }
    }
    return null;
  }

  function partProcessingText(row: Record<string, unknown>, keys: string[], fallback = "-") {
    const value = partProcessingValue(row, keys);
    if (value === null) {
      return fallback;
    }
    const textValue = getString(value);
    if (textValue) {
      return textValue;
    }
    const numberValue = getNumberLike(value);
    if (numberValue !== null) {
      return String(numberValue);
    }
    return fallback;
  }

  function partProcessingDateTimeText(value: unknown) {
    const text = getString(value);
    if (!text || text === "-") {
      return "-";
    }
    const match = text.match(/^(\d{4}-\d{2}-\d{2})[T\s](\d{2}:\d{2}:\d{2})/);
    if (match) {
      return `${match[1]} ${match[2]}`;
    }
    const cleaned = text.replace("T", " ").replace(/(?:Z|[+-]\d{2}:?\d{2})$/i, "").trim();
    return cleaned || "-";
  }

  function partProcessingOutsourceText(row: Record<string, unknown>) {
    const value =
      getBoolean(row.isOutsourced) ??
      getBoolean(row.is_outsourced) ??
      getBoolean(row.outsourced) ??
      getBoolean(row.outsource);
    if (value !== null) {
      return value ? "是" : "否";
    }
    return partProcessingText(row, ["outsourceStatus", "outsource_status", "outsourcedText", "outsourced_text"], "-");
  }

  function partProcessingProgressText(row: Record<string, unknown>) {
    const text = partProcessingText(row, ["progressText", "progress_text", "progressRate", "progress_rate"], "");
    if (text) {
      return text;
    }
    const progress = getNumberLike(row.progress ?? row.progressPercent ?? row.progress_percent);
    if (progress === null) {
      return "-";
    }
    return progress > 0 && progress <= 1 ? `${Math.round(progress * 100)}%` : `${progress}%`;
  }

  function partProcessingOperationText(row: Record<string, unknown>) {
    const processName = partProcessingText(row, ["processName", "process_name", "procedureName", "procedure_name"], "");
    const faceDetail = partProcessingText(row, ["faceDetail", "face_detail", "faceName", "face_name"], "");
    if (processName && faceDetail) {
      return `${processName}（${faceDetail}）`;
    }
    if (processName) {
      return processName;
    }
    const operationName = partProcessingText(row, ["operationName", "operation_name", "operation", "process"], "");
    const simplified = operationName
      .replace(/^[^\s]+[\s]+/, "")
      .replace(/-U[0-9A-Fa-f]{8}$/i, "")
      .trim();
    return simplified || operationName || "-";
  }

  function partProcessingTimeRange(row: Record<string, unknown>, startKeys: string[], endKeys: string[]) {
    const startValue = partProcessingValue(row, startKeys);
    const endValue = partProcessingValue(row, endKeys);
    const start = partProcessingDateTimeText(startValue);
    const end = partProcessingDateTimeText(endValue);
    if (start !== "-" && end !== "-") {
      return `${start} ~ ${end}`;
    }
    return start !== "-" ? start : end;
  }

  function partProcessingTimeValue(
    row: Record<string, unknown>,
    startKeys: string[],
    endKeys: string[],
    singleKeys: string[],
  ) {
    const range = partProcessingTimeRange(row, startKeys, endKeys);
    return range === "-" ? partProcessingDateTimeText(partProcessingValue(row, singleKeys)) : range;
  }

  function buildPartProcessingWidget(result: PartProcessingStatusResult): MessageWidget {
    const summary = getRecord(result.summary) ?? {};
    const part = getRecord(result.part);
    const statusLabel = getString(summary.statusLabel ?? summary.status_label);
    const progress = getNumberLike(summary.progress);
    const completedCount = getNumberLike(summary.completedCount ?? summary.completed_count);
    const runningCount = getNumberLike(summary.runningCount ?? summary.running_count);
    const outsourcedCount = getNumberLike(summary.outsourcedCount ?? summary.outsourced_count);
    const rows = result.rows.map((row, index) => ({
      sequence: index + 1,
      operation: partProcessingOperationText(row),
      machine: partProcessingText(row, [
        "equipment",
        "equipmentName",
        "equipment_name",
        "machine",
        "machineName",
        "machine_name",
        "resource",
        "resourceName",
        "resource_name",
      ]),
      plannedTime: partProcessingTimeValue(
        row,
        ["plannedStart", "planned_start", "planStart", "plan_start", "startPlanTime", "plan_start_time"],
        ["plannedEnd", "planned_end", "planEnd", "plan_end", "endPlanTime", "plan_end_time"],
        ["plannedTime", "planned_time", "planTime", "plan_time"],
      ),
      actualTime: partProcessingTimeValue(
        row,
        ["actualStart", "actual_start", "startActualTime", "actual_start_time"],
        ["actualEnd", "actual_end", "endActualTime", "actual_end_time"],
        ["actualTime", "actual_time"],
      ),
      status: partProcessingText(row, ["statusLabel", "status_label", "status", "state", "operationStatus", "operation_status"]),
      progress: partProcessingProgressText(row),
      outsourced: partProcessingOutsourceText(row),
      latestReportTime: partProcessingDateTimeText(partProcessingValue(row, [
        "latestReportTime",
        "latest_report_time",
        "lastReportTime",
        "last_report_time",
        "reportedAt",
        "reported_at",
        "workReportTime",
        "work_report_time",
      ])),
    }));
    const hasActualTime = rows.some((row) => row.actualTime !== "-");
    const hasOutsourced = rows.some((row) => row.outsourced === "是");
    const hasLatestReportTime = rows.some((row) => row.latestReportTime !== "-");
    const partRows = part
      ? [
          {
            partName: partProcessingText(part, ["partName", "part_name"], "-"),
            quantity: partProcessingText(part, ["quantity"], "-"),
            material: partProcessingText(part, ["material"], "-"),
            dimension: partProcessingText(part, ["dimension"], "-"),
            processName: partProcessingText(
              part,
              ["processCode", "process_code", "routeCode", "route_code", "processName", "process_name"],
              "-",
            ),
            status: partProcessingText(part, ["statusLabel", "status_label", "status"], "-"),
          },
        ]
      : [];
    return {
      id: `part-processing-status-${result.moldNo}-${result.partNo}-${Date.now()}`,
      type: "part.processing.status",
      title: `${result.moldNo} / ${result.partNo} 加工情况`,
      badges: ["只读查询", "加工信息"],
      stats: [
        { label: "模具号", value: result.moldNo },
        { label: "零件号", value: result.partNo },
        ...(part ? [{ label: "零件名称", value: partProcessingText(part, ["partName", "part_name"], "-") }] : []),
        ...(result.projectNo ? [{ label: "项目号", value: result.projectNo }] : []),
        ...(statusLabel ? [{ label: "总体状态", value: statusLabel }] : []),
        ...(progress !== null ? [{ label: "总进度", value: `${progress}%` }] : []),
        { label: "工序数", value: rows.length },
        ...(completedCount !== null ? [{ label: "已完成", value: completedCount }] : []),
        ...(runningCount !== null ? [{ label: "加工中", value: runningCount }] : []),
        ...(outsourcedCount !== null ? [{ label: "已委外", value: outsourcedCount }] : []),
      ],
      sections: [
        ...(partRows.length
          ? [
              {
                title: "零件信息",
                columns: [
                  { key: "partName", label: "零件名称" },
                  { key: "quantity", label: "数量" },
                  { key: "material", label: "材料" },
                  { key: "dimension", label: "规格" },
                  { key: "processName", label: "工艺路线" },
                  { key: "status", label: "零件状态" },
                ],
                rows: partRows,
              },
            ]
          : []),
        {
          title: "加工信息",
          columns: [
            { key: "sequence", label: "序号" },
            { key: "operation", label: "工序" },
            { key: "machine", label: "机台" },
            { key: "plannedTime", label: "计划时间" },
            ...(hasActualTime ? [{ key: "actualTime", label: "实际时间" }] : []),
            { key: "status", label: "状态" },
            { key: "progress", label: "进度" },
            ...(hasOutsourced ? [{ key: "outsourced", label: "委外" }] : []),
            ...(hasLatestReportTime ? [{ key: "latestReportTime", label: "最新报工" }] : []),
          ],
          rows,
          total: rows.length,
          unit: "道",
          emptyText: "暂无加工信息",
        },
      ],
    };
  }

  function buildSchedulingOrderPartsWidget(orderNo: string, parts: EmbeddedSchedulingOrderPartRow[]): MessageWidget {
    return {
      id: `scheduling-order-parts-${orderNo}-${Date.now()}`,
      type: "scheduling.order.parts",
      title: `${orderNo} 零件清单`,
      badges: ["只读查询", "排产工单"],
      stats: [
        { label: "工单号", value: orderNo },
        { label: "零件数", value: parts.length },
      ],
      sections: [
        {
          title: "零件清单",
          columns: [
            { key: "sequence", label: "序号" },
            { key: "partNo", label: "零件号" },
            { key: "partName", label: "零件名称" },
            { key: "moldNo", label: "模具号" },
            { key: "quantity", label: "数量" },
            { key: "status", label: "状态" },
            { key: "operationCount", label: "工序数" },
          ],
          rows: parts,
          total: parts.length,
          unit: "个",
          emptyText: "未查询到该工单零件",
        },
      ],
    };
  }

  function showSchedulingOrderPartsFromChat(content: string) {
    const cleanContent = content.trim();
    if (!cleanContent || busy) {
      return;
    }
    appendLocalMessage("user", cleanContent);
    const orderNo = extractSchedulingOrderFromText(cleanContent);
    if (!orderNo) {
      appendLocalAssistantMessage("请提供要查看零件的排产工单号，例如：查看 WO202606130003 的零件。", "工单零件清单");
      return;
    }
    setBusy(true);
    void listEmbeddedSchedulingOrderParts(orderNo)
      .then((parts) => {
        appendLocalAssistantMessage(
          parts.length ? `已查询到 ${orderNo} 的 ${parts.length} 个零件。` : `未查询到 ${orderNo} 的零件。`,
          "工单零件清单",
          [buildSchedulingOrderPartsWidget(orderNo, parts)],
        );
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(error instanceof Error ? error.message : "查询工单零件失败。", "工单零件清单");
      })
      .finally(() => setBusy(false));
  }

  function showPartProcessingStatusFromChat(
    content: string,
    options: { appendUser?: boolean; fallbackPartNo?: string | null } = {},
  ) {
    const cleanContent = content.trim();
    if (!cleanContent || busy) {
      return;
    }
    if (options.appendUser !== false) {
      appendLocalMessage("user", cleanContent);
    }
    const query = resolvePartProcessingQuery(cleanContent, schedulingContext);
    if (!query.partNo && options.fallbackPartNo) {
      query.partNo = options.fallbackPartNo;
    }
    if (!query.partNo && !query.moldNo) {
      appendLocalAssistantMessage(
        "请同时提供模具号和零件号后再查询加工情况，例如：查看模具 M250238-P4 零件 LB-01 的加工情况。",
        "零件加工情况",
      );
      return;
    }
    if (query.partNo && !query.moldNo) {
      setPendingPartProcessingPartNoValue(query.partNo);
      appendLocalAssistantMessage(
        `要查询零件 ${query.partNo} 的加工情况，还需要补充模具号。可以直接回复：模具 M250238-P4。`,
        "零件加工情况",
      );
      return;
    }
    if (query.moldNo && !query.partNo) {
      appendLocalAssistantMessage(
        `要查询模具 ${query.moldNo} 下的零件加工情况，还需要补充零件号。`,
        "零件加工情况",
      );
      return;
    }
    const moldNo = query.moldNo;
    const partNo = query.partNo;
    if (!moldNo || !partNo) {
      return;
    }
    setPendingPartProcessingPartNoValue(null);
    setBusy(true);
    void getPartProcessingStatus({
      moldNo,
      partNo,
      projectNo: query.projectNo,
    })
      .then((result) => {
        appendLocalAssistantMessage(
          result.rows.length
            ? `已查询到 ${result.moldNo} / ${result.partNo} 的加工情况。`
            : `未查询到 ${result.moldNo} / ${result.partNo} 的加工信息。`,
          "零件加工情况",
          [buildPartProcessingWidget(result)],
        );
        touchSession(sessionId);
      })
      .catch((error: unknown) => {
        appendLocalAssistantMessage(error instanceof Error ? error.message : "查询零件加工情况失败。", "零件加工情况");
      })
      .finally(() => setBusy(false));
  }

  function latestEmbeddedPreplanValues(): Record<string, unknown> | null {
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      const interaction = messages[index]?.interaction;
      if (interaction?.actionType === "embedded.preplan.open") {
        const values = getRecord(interaction.values);
        if (values && getRecordArray(values.outsourceRows).length > 0) {
          return values;
        }
      }
    }
    return null;
  }

  function showEmbeddedOutsourceSuggestionsFromChat(content: string) {
    const cleanContent = content.trim();
    if (!cleanContent || busy) {
      return;
    }
    appendLocalMessage("user", cleanContent);
    const values = latestEmbeddedPreplanValues();
    if (!values) {
      appendLocalAssistantMessage(
        "当前会话还没有可用的预排产委外建议。请先生成预排产方案，例如：给 WO202606110001 做预排产。",
        "委外建议",
      );
      return;
    }
    const title = getString(values.title) ?? "预排产方案";
    const stats = getRecordArray(values.stats) as NonNullable<MessageWidget["stats"]>;
    const outsourceSection = getRecord(values.outsourceSection);
    const supplierSection = getRecord(values.supplierSection);
    const sections = [outsourceSection, supplierSection].filter(Boolean) as NonNullable<MessageWidget["sections"]>;
    const widget: MessageWidget = {
      id: `embedded-outsource-suggestions-${Date.now()}`,
      type: "scheduling.outsource.suggestion",
      title: `${title} - 委外建议`,
      subtitle: "来自最近一次预排产结果；阶段4先选择委外范围，确认前不写入",
      badges: ["委外建议", "只读预览"],
      stats,
      sections,
    };
    appendLocalAssistantMessage(
      "已从最近一次预排产结果中取出委外建议和候选供应商。当前只展示预览，不写入排产系统。",
      "委外建议",
      [widget],
    );
    if (/(选择|处理|供应商|接受|忽略|复核)/.test(cleanContent)) {
      openEmbeddedOutsourceChoiceCard(values);
      return;
    }
    appendLocalAssistantMessage(
      "委外建议生成完毕，下一步建议转[正式排产](agent-action:embedded-preplan-formal-schedule)。",
      "下一步建议",
      undefined,
      undefined,
      [
        {
          id: "embedded-preplan-formal-schedule",
          title: "正式排产",
          description: "进入最近一次预排产方案的正式排产确认",
          actionType: "embedded.preplan.formal_schedule.open",
          completeBeforeOpenInteractionType: "embedded.preplan.open",
          riskLevel: "high",
        },
      ],
    );
  }

  function openEmbeddedPreplanOutsourceSuggestions(action: UIAction) {
    const prompt = uiActionPrompt(action) || "查看刚才预排产方案里的委外建议";
    showEmbeddedOutsourceSuggestionsFromChat(prompt);
  }

  function openEmbeddedPreplanFormalSchedule(action: UIAction) {
    completeLatestInteractionBeforeUiAction(action);
    const values = latestEmbeddedPreplanValues();
    if (!values) {
      appendLocalAssistantMessage(
        "当前会话还没有可用于正式排产的预排产结果。请先生成预排产方案。",
        "排产确认",
      );
      return;
    }
    openFormalScheduleFromEmbeddedPreplan(values);
  }

  function completeLatestInteractionBeforeUiAction(action: UIAction) {
    const targetActionType = getString(action.completeBeforeOpenInteractionType);
    if (!targetActionType) {
      return;
    }
    for (let index = messages.length - 1; index >= 0; index -= 1) {
      const interaction = messages[index]?.interaction;
      if (interaction?.actionType === targetActionType) {
        const key = interactionIdentity(interaction);
        setSubmittedInteractionKeys((current) => {
          if (current.has(key)) {
            return current;
          }
          const next = new Set(current);
          next.add(key);
          return next;
        });
        return;
      }
    }
  }

  function renderMoldZipProgressCard(key = "mold-zip-progress-card") {
    if (!moldZipProgress) {
      return null;
    }
    return (
      <article className="message-row" data-role="assistant" key={key}>
        <div className="message-avatar" data-role="assistant">
          <Bot size={17} />
        </div>
        <div className="message-bubble" data-role="assistant">
          <ProductionMoldZipImportCard displayPercent={moldZipDisplayPercent} progress={moldZipProgress} />
        </div>
      </article>
    );
  }

  function renderWorkOrderGenerationPanel(key = "work-order-generation-card") {
    if (!workOrderGenerationPanel.visible || workOrderGenerationPanel.mode !== "inline") {
      return null;
    }
    return (
      <article className="message-row" data-role="assistant" key={key}>
        <div className="message-avatar" data-role="assistant">
          <Bot size={17} />
        </div>
        <div className="message-bubble" data-role="assistant">
          <ProductionWorkOrderGenerationCard
            state={workOrderGenerationPanel}
            onRefresh={refreshProductionWorkOrderGenerationPanel}
            onSubmit={submitProductionWorkOrderGeneration}
            onToggle={toggleProductionWorkOrderCandidate}
            onToggleAll={toggleAllProductionWorkOrderCandidates}
          />
        </div>
      </article>
    );
  }

  function renderGeneratedWorkOrderCard(key = "generated-work-orders-card") {
    if (!generatedWorkOrderCard.visible) {
      return null;
    }
    return (
      <article className="message-row" data-role="assistant" key={key}>
        <div className="message-avatar" data-role="assistant">
          <Bot size={17} />
        </div>
        <div className="message-bubble" data-role="assistant">
          <GeneratedWorkOrdersCard state={generatedWorkOrderCard} />
        </div>
      </article>
    );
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
    const values = getRecord(interaction.values) ?? {};
    const actionType = String(interaction.actionType ?? interaction.id ?? "").trim();
    const supplierOrderId = getString(values.orderSupplierId);
    const supplierExceptionSubmitted =
      actionType === "procurement.supplier_exception.submit" &&
      Boolean(supplierOrderId && supplierExceptionSubmittedOrderIds.has(supplierOrderId));
    const reusableOpenAction =
      actionType === "scheduling.view.open" ||
      actionType === "scheduling.outsource_modal.open" ||
      actionType === "scheduling.route_adjustment_modal.open";
    return {
      submitting: submittingInteractionKey === key,
      submitted:
        (!reusableOpenAction && submittedInteractionKeys.has(key)) ||
        getBooleanLike(values.submitted) === true ||
        supplierExceptionSubmitted ||
        Boolean(designImportKey && completedDesignImportKeys.has(designImportKey)),
    };
  }

  function dismissWorkOrderGenerationPanelForMessage(content: string) {
    if (!workOrderGenerationPanel.visible || workOrderGenerationPanel.submitting) {
      return;
    }
    if (workOrderGenerationIntent(content)) {
      return;
    }
    setWorkOrderGenerationPanel(EMPTY_WORK_ORDER_GENERATION_PANEL);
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
    dismissWorkOrderGenerationPanelForMessage(cleanContent);
    if (todoOnly) {
      void openTodoInputInChat(cleanContent, attachments);
      return;
    }
    const awaitingMoldOutsourcePrompt =
      pendingMoldOutsourcePromptRef.current ||
      readStoredMoldOutsourcePrompt(sessionId) ||
      hasRecentMoldOutsourcePrompt(messagesRef.current) ||
      (isBareMoldNoText(cleanContent) && hasRecentMoldWholeOutsourceContext(messagesRef.current));
    if (!attachments.length && schedulingInlineToolsEnabled && awaitingMoldOutsourcePrompt) {
      const moldNo = extractMoldNoFromText(cleanContent);
      if (moldNo) {
        appendLocalMessage("user", cleanContent);
        setPendingMoldOutsourcePromptValue(false);
        openMoldWholeOutsourceConfirmation(moldNo);
        return;
      }
    }
    if (!attachments.length && schedulingInlineToolsEnabled && moldWholeOutsourceIntent(cleanContent)) {
      openMoldWholeOutsourceFromChat(cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && embeddedOutsourceSuggestionIntent(cleanContent)) {
      showEmbeddedOutsourceSuggestionsFromChat(cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && schedulingOutsourceModalIntent(cleanContent)) {
      openSchedulingOutsourceModalCard(cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && schedulingRouteAdjustmentModalIntent(cleanContent)) {
      openSchedulingRouteAdjustmentModalCard(cleanContent);
      return;
    }
    if (!attachments.length && procurementExceptionReportEnabled && exceptionReportIntent(cleanContent)) {
      void openProcurementExceptionReportCard(cleanContent);
      return;
    }
    if (!attachments.length && outsourceConversationEnabled && exceptionReportIntent(cleanContent)) {
      void openOutsourceExceptionReportCard(cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && exceptionReportIntent(cleanContent)) {
      void openExceptionReportCard(cleanContent);
      return;
    }
    const pendingPartProcessingPartNo =
      pendingPartProcessingPartNoRef.current ?? readStoredPartProcessingPrompt(sessionId);
    if (!attachments.length && schedulingInlineToolsEnabled && pendingPartProcessingPartNo) {
      const moldNo = extractMoldNoFromText(cleanContent);
      const partNo = extractPartNoFromText(cleanContent, moldNo) ?? pendingPartProcessingPartNo;
      if (moldNo && partNo) {
        appendLocalMessage("user", cleanContent);
        showPartProcessingStatusFromChat(`查看模具 ${moldNo} 零件 ${partNo} 的加工情况`, {
          appendUser: false,
          fallbackPartNo: partNo,
        });
        return;
      }
    }
    if (!attachments.length && schedulingInlineToolsEnabled && schedulingOrderPartsIntent(cleanContent)) {
      showSchedulingOrderPartsFromChat(cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && partProcessingStatusIntent(cleanContent)) {
      showPartProcessingStatusFromChat(cleanContent);
      return;
    }
    const schedulingView = attachments.length || !schedulingInlineToolsEnabled ? null : schedulingViewIntent(cleanContent);
    if (schedulingView) {
      appendLocalMessage("user", cleanContent);
      openSchedulingViewCard(schedulingView, cleanContent);
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && formalSchedulingIntent(cleanContent)) {
      appendLocalMessage("user", cleanContent);
      const orders = extractSchedulingOrdersFromText(cleanContent);
      if (batchSchedulingIntent(cleanContent)) {
        openSchedulingWriteConfirmationCard("scheduling.batch_schedule.confirm", {
          ...schedulingContext,
          orders: orders.length > 0 ? orders : undefined,
          batchScope: orders.length > 0 ? "explicit_orders" : "pending_orders",
          status: "pending",
          action: "run",
          query: cleanContent,
        });
        return;
      }
      openSchedulingWriteConfirmationCard("scheduling.formal_schedule.confirm", {
        ...schedulingContext,
        order: orders[0] ?? schedulingContext.order,
        action: "run",
        query: cleanContent,
      });
      return;
    }
    if (!attachments.length && schedulingInlineToolsEnabled && embeddedPreplanIntent(cleanContent)) {
      runEmbeddedPreplanFromChat(cleanContent);
      return;
    }
    setBusy(true);
    void sendMessage(sessionId, cleanContent, attachments, effectiveRoleResidentKey || undefined, displayContent)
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

  function handleUiActionClick(action: UIAction) {
    if (busy || uploadingFile || workflowSubmitting) {
      return;
    }
    if (action.actionType === CONVERSATION_FOCUS_ACTION) {
      const messageId =
        getString((action as UIAction & { messageId?: unknown }).messageId) ??
        (typeof (action as UIAction & { notificationId?: unknown }).notificationId === "number"
          ? agentNotificationMessageId((action as UIAction & { notificationId: number }).notificationId)
          : "");
      const prompt = uiActionPrompt(action);
      if (messageId) {
        applyConversationFocus(messageId, prompt);
        return;
      }
      if (prompt) {
        queuePreparedMessage(prompt);
      }
      return;
    }
    if (action.actionType === ERP_PAGE_OPEN_ACTION) {
      if (!requestErpNavigation(action)) {
        appendLocalAssistantMessage("当前不在 ERP 内嵌会话中，无法打开业务页面。", "系统通知");
      }
      return;
    }
    if (action.actionType === "embedded.preplan.outsource_suggestions.open") {
      completeLatestInteractionBeforeUiAction(action);
      openEmbeddedPreplanOutsourceSuggestions(action);
      return;
    }
    if (action.actionType === "embedded.preplan.formal_schedule.open") {
      openEmbeddedPreplanFormalSchedule(action);
      return;
    }
    const derivedNavigate = deriveErpNavigateFromSuggestedAction(action);
    if (derivedNavigate) {
      if (!requestErpNavigation(derivedNavigate)) {
        const prompt = uiActionPrompt(action);
        if (prompt) {
          queuePreparedMessage(prompt);
        }
      }
      return;
    }
    if (action.actionType !== SUGGESTED_QUESTION_ACTION) {
      return;
    }
    const prompt = uiActionPrompt(action);
    if (!prompt) {
      return;
    }
    queuePreparedMessage(action.prompt || prompt);
  }

  useEffect(() => {
    const pendingFocus = takePendingConversationFocus();
    if (!pendingFocus?.messageId) {
      return;
    }
    let attempts = 0;
    let timer = 0;
    const tryFocus = () => {
      if (applyConversationFocus(pendingFocus.messageId, pendingFocus.prompt)) {
        return;
      }
      attempts += 1;
      if (attempts < 10) {
        timer = window.setTimeout(tryFocus, 300);
      }
    };
    timer = window.setTimeout(tryFocus, 150);
    return () => {
      if (timer) {
        window.clearTimeout(timer);
      }
    };
  }, [messagesScrollKey, sessionId, takePendingConversationFocus]);

  function handlePendingLaunch(launch: PendingSessionLaunch) {
    const content = launch.content.trim();
    const workOrderMode = workOrderGenerationEnabled ? workOrderGenerationIntentMode(content) : null;
    if (workOrderMode === "direct") {
      void directGenerateProductionWorkOrders(content);
      return;
    }
    if (workOrderMode === "preview") {
      openProductionWorkOrderGenerationPanel(content, "inline");
      return;
    }
    queuePreparedMessage(content, launch.attachments ?? [], launch.displayContent);
  }

  function refreshPurchaseWorkbench() {
    if (!canShowPurchaseWorkbench) {
      return;
    }
    setPurchaseWorkbenchLoading(true);
    setPurchaseWorkbenchError("");
    void listProcurementPurchaseOrders()
      .then((orders) => setPurchaseWorkbenchOrders(orders))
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
      const boundOrderSupplierId =
        action === "followup" || action === "exception" ? group.orderSupplierIds?.[0] : null;
      if (boundOrderSupplierId) {
        try {
          const session = await ensureBuyerSupplierOrderSession(boundOrderSupplierId);
          addSession({
            sessionId: session.session_id,
            title: session.title ?? title,
            roleResidentKey: (getString(session.state.roleResidentKey) ?? effectiveRoleResidentKey) || "purchase_user",
            conversationKind: "supplier_order",
            updatedAt: sessionSummaryUpdatedAt(session),
          });
          setPendingLaunch(session.session_id, { content, displayContent });
          router.push(currentRoleSessionPath(session.session_id));
          return;
        } catch {
          // 旧链路依赖供应商订单会话；如果后端暂时找不到绑定任务，仍打开普通采购会话承接跟单。
        }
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
      });
      setPendingLaunch(session.session_id, { content, displayContent });
      router.push(currentRoleSessionPath(session.session_id));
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
    const pendingLaunch = takePendingLaunch(sessionId);
    if (pendingLaunch) {
      handlePendingLaunch(pendingLaunch);
    }
  }, [sessionId, takePendingLaunch]);

  useEffect(() => {
    setApprovalBootstrapReady(!approvalBootstrapEnabled);
  }, [approvalBootstrapEnabled, effectiveRoleResidentKey, sessionId]);

  useEffect(() => {
    setLocallyPublishedBuyerTaskIds(new Set());
  }, [sessionId]);

  useEffect(() => {
    if (moldZipPollTimerRef.current !== null) {
      window.clearTimeout(moldZipPollTimerRef.current);
      moldZipPollTimerRef.current = null;
    }
    clearMoldZipProgressAnimationTimer();
    setMoldZipProgress(null);
    setMoldZipDisplayPercentValue(0);
    moldZipCompletionNotifiedRef.current = "";
    return () => {
      if (moldZipPollTimerRef.current !== null) {
        window.clearTimeout(moldZipPollTimerRef.current);
        moldZipPollTimerRef.current = null;
      }
      clearMoldZipProgressAnimationTimer();
    };
  }, [moldZipUploadEnabled, sessionId]);

  useEffect(() => {
    setWorkOrderGenerationPanel(EMPTY_WORK_ORDER_GENERATION_PANEL);
    setGeneratedWorkOrderCard(EMPTY_GENERATED_WORK_ORDER_CARD);
    const storedPending = readStoredMoldOutsourcePrompt(sessionId);
    pendingMoldOutsourcePromptRef.current = storedPending;
    setPendingMoldOutsourcePrompt(storedPending);
    const storedPartProcessingPartNo = readStoredPartProcessingPrompt(sessionId);
    pendingPartProcessingPartNoRef.current = storedPartProcessingPartNo;
    setPendingPartProcessingPartNo(storedPartProcessingPartNo);
  }, [sessionId, workOrderGenerationEnabled]);

  useEffect(() => {
    if (!workOrderGenerationEnabled || !stateWorkOrderGeneration) {
      return;
    }
    const result = getRecord(stateWorkOrderGeneration.result);
    if (!result) {
      return;
    }
    const query = (getRecord(stateWorkOrderGeneration.query) ?? {}) as ProductionWorkOrderCandidateQuery;
    setWorkOrderGenerationPanel({
      visible: true,
      mode: "inline",
      loading: false,
      submitting: false,
      query,
      candidates: [],
      selectedPartIds: [],
      error: null,
      result: result as ProductionWorkOrderGenerateResult,
      anchorMessageId: null,
    });
    setGeneratedWorkOrderCard(EMPTY_GENERATED_WORK_ORDER_CARD);
  }, [workOrderGenerationEnabled, stateWorkOrderGeneration]);

  useEffect(() => {
    if (!moldZipUploadEnabled || !stateMoldZipImport) {
      return;
    }
    const restored = normalizeMoldZipProgress(stateMoldZipImport, {
      zipFileName:
        getString(stateMoldZipImport.zipFileName) ??
        getString(stateMoldZipImport.zip_file_name) ??
        null,
    });
    if (!restored.taskId && !restored.moldNo && !restored.zipFileName) {
      return;
    }
    if (isMoldZipImportFinished(restored.status)) {
      return;
    }
    setMoldZipProgress((current) => {
      if (
        current?.taskId === restored.taskId &&
        current?.status === restored.status &&
        current?.processedPartCount === restored.processedPartCount &&
        current?.successPartCount === restored.successPartCount &&
        current?.failedPartCount === restored.failedPartCount
      ) {
        return current;
      }
      return restored;
    });
    syncMoldZipProgressPercent(moldZipProgressPercent(restored), {
      immediate: isMoldZipImportFinished(restored.status),
    });
    if (restored.taskId && !isMoldZipImportFinished(restored.status)) {
      scheduleMoldZipPoll(restored);
    }
  }, [moldZipUploadEnabled, sessionId, stateMoldZipImport]);

  useEffect(() => {
    const target = moldZipProgress ? moldZipProgressPercent(moldZipProgress) : 0;
    syncMoldZipProgressPercent(target);
  }, [moldZipProgress]);

  useEffect(() => {
    if (!capability.buyerTasks) {
      setProcurementSuppliers([]);
      return;
    }
    let cancelled = false;
    void listProcurementSuppliers()
      .then((items) => {
        if (!cancelled) {
          setProcurementSuppliers(items);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setProcurementSuppliers([]);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [capability.buyerTasks]);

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
        touchSession(sessionId);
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
  }, [approvalBootstrapEnabled, effectiveRoleResidentKey, onSessionEventsRefresh, sessionId, touchSession]);

  useEffect(() => {
    const stream = messageStreamRef.current;
    if (!stream) {
      return;
    }
    const frame = window.requestAnimationFrame(() => {
      stream.scrollTop = stream.scrollHeight;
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
      const site = group.receiveSiteOptions?.[0] ?? {};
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

  function setWorkOrderGenerationLoading(query: ProductionWorkOrderCandidateQuery, mode: WorkOrderGenerationMode) {
    setWorkOrderGenerationPanel({
      visible: true,
      mode,
      loading: true,
      submitting: false,
      query,
      candidates: [],
      selectedPartIds: [],
      error: null,
      result: null,
      anchorMessageId: null,
    });
  }

  async function fetchProductionWorkOrderCandidates(query: ProductionWorkOrderCandidateQuery) {
    const rows = (await listProductionWorkOrderCandidates(sessionId, query))
      .map((item) => normalizeProductionWorkOrderCandidate(item))
      .filter((item): item is WorkOrderCandidateRow => Boolean(item));
    touchSession(sessionId);
    return rows;
  }

  async function loadProductionWorkOrderCandidates(
    query: ProductionWorkOrderCandidateQuery,
    mode: WorkOrderGenerationMode,
    options: { showLoading?: boolean } = {},
  ) {
    const showLoading = options.showLoading !== false;
    if (showLoading) {
      setWorkOrderGenerationLoading(query, mode);
    }
    try {
      const rows = await fetchProductionWorkOrderCandidates(query);
      const selectableIds = rows.filter((item) => item.selectable).map((item) => item.partId);
      if (selectableIds.length === 0) {
        setWorkOrderGenerationPanel(EMPTY_WORK_ORDER_GENERATION_PANEL);
        appendLocalAssistantMessage(blockedWorkOrderReasonMessage(rows), "生产工单");
        return;
      }
      setWorkOrderGenerationPanel((current) => ({
        ...current,
        mode,
        visible: true,
        loading: false,
        candidates: rows,
        selectedPartIds: selectableIds,
        error: null,
      }));
      const anchorMessageId = appendLocalAssistantMessage(
        `找到 ${selectableIds.length} 个可下工单零件，已在下方卡片展示，可全选或调整后批量下达。`,
        "生产工单",
      );
      setWorkOrderGenerationPanel((current) => ({ ...current, anchorMessageId }));
    } catch (error) {
      if (!showLoading) {
        setWorkOrderGenerationPanel(EMPTY_WORK_ORDER_GENERATION_PANEL);
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "生产工单候选读取失败。",
          "生产工单",
        );
        return;
      }
      setWorkOrderGenerationPanel((current) => ({
        ...current,
        mode,
        loading: false,
        candidates: [],
        selectedPartIds: [],
        error: error instanceof Error ? error.message : "生产工单候选读取失败。",
      }));
    }
  }

  function openProductionWorkOrderGenerationPanel(content: string, mode: WorkOrderGenerationMode = "inline") {
    appendLocalMessage("user", content);
    const query = extractWorkOrderCandidateQuery(content, moldZipProgress?.moldNo);
    setGeneratedWorkOrderCard(EMPTY_GENERATED_WORK_ORDER_CARD);
    setBusy(true);
    void loadProductionWorkOrderCandidates(query, mode, { showLoading: false }).finally(() => setBusy(false));
  }

  async function directGenerateProductionWorkOrders(content: string) {
    appendLocalMessage("user", content);
    const query = extractWorkOrderCandidateQuery(content, moldZipProgress?.moldNo);
    setWorkOrderGenerationPanel(EMPTY_WORK_ORDER_GENERATION_PANEL);
    setGeneratedWorkOrderCard(EMPTY_GENERATED_WORK_ORDER_CARD);
    setBusy(true);
    try {
      const rows = await fetchProductionWorkOrderCandidates(query);
      const selectableIds = rows.filter((item) => item.selectable).map((item) => item.partId);
      if (selectableIds.length === 0) {
        appendLocalAssistantMessage(blockedWorkOrderReasonMessage(rows), "生产工单");
        return;
      }
      const result = await generateProductionWorkOrders(sessionId, {
        partIds: selectableIds,
        targets: selectableIds.map((partId) => ({ targetType: "part", partId })),
        candidateQuery: query,
      });
      const generatedCount = workOrderGenerateCount(result, "generatedWorkOrderCount", "generated_work_order_count");
      const skippedCount = workOrderGenerateCount(result, "skippedPartCount", "skipped_part_count");
      const anchorMessageId = appendLocalAssistantMessage(
        `已下达生产工单 ${generatedCount} 张，${formatGeneratedWorkOrderNumbers(result)}${skippedCount > 0 ? `；未下达 ${skippedCount} 个零件` : ""}。下方卡片可查看本次工单。`,
        "生产工单",
        undefined,
        undefined,
        workOrderPreplanSuggestionActions(query, result),
      );
      setGeneratedWorkOrderCard({
        visible: true,
        result,
        query,
        anchorMessageId,
      });
      touchSession(sessionId);
    } catch (error) {
      appendLocalAssistantMessage(
        error instanceof Error ? error.message : "生产工单直接下达失败。",
        "生产工单",
      );
    } finally {
      setBusy(false);
    }
  }

  function refreshProductionWorkOrderGenerationPanel() {
    if (!workOrderGenerationPanel.visible || workOrderGenerationPanel.loading || workOrderGenerationPanel.submitting) {
      return;
    }
    void loadProductionWorkOrderCandidates(workOrderGenerationPanel.query, workOrderGenerationPanel.mode);
  }

  function toggleProductionWorkOrderCandidate(partId: number) {
    setWorkOrderGenerationPanel((current) => {
      if (current.submitting) {
        return current;
      }
      const selected = new Set(current.selectedPartIds);
      if (selected.has(partId)) {
        selected.delete(partId);
      } else if (current.candidates.some((item) => item.partId === partId && item.selectable)) {
        selected.add(partId);
      }
      return { ...current, selectedPartIds: Array.from(selected) };
    });
  }

  function toggleAllProductionWorkOrderCandidates() {
    setWorkOrderGenerationPanel((current) => {
      if (current.submitting) {
        return current;
      }
      const selectableIds = current.candidates.filter((item) => item.selectable).map((item) => item.partId);
      const selected = new Set(current.selectedPartIds);
      const allSelected = selectableIds.length > 0 && selectableIds.every((partId) => selected.has(partId));
      return { ...current, selectedPartIds: allSelected ? [] : selectableIds };
    });
  }

  function submitProductionWorkOrderGeneration() {
    const partIds = workOrderGenerationPanel.selectedPartIds;
    if (!partIds.length) {
      appendLocalAssistantMessage("请先勾选要生成工单的零件，或点击“全选可生成”。", "生产工单");
      return;
    }
    setWorkOrderGenerationPanel((current) => ({ ...current, submitting: true, error: null, result: null }));
    const candidateQuery = workOrderGenerationPanel.query;
    void generateProductionWorkOrders(sessionId, {
      partIds,
      targets: partIds.map((partId) => ({ targetType: "part", partId })),
      candidateQuery,
    })
      .then((result) => {
        const generatedCount = workOrderGenerateCount(result, "generatedWorkOrderCount", "generated_work_order_count");
        const skippedCount = workOrderGenerateCount(result, "skippedPartCount", "skipped_part_count");
        const anchorMessageId = appendLocalAssistantMessage(
          `已生成 ${generatedCount} 张工单，${formatGeneratedWorkOrderNumbers(result)}${skippedCount > 0 ? `；未生成 ${skippedCount} 个零件` : ""}。`,
          "生产工单",
          undefined,
          undefined,
          workOrderPreplanSuggestionActions(candidateQuery, result),
        );
        setWorkOrderGenerationPanel((current) => ({
          ...current,
          submitting: false,
          selectedPartIds: [],
          result: null,
        }));
        setGeneratedWorkOrderCard({
          visible: true,
          result,
          query: candidateQuery,
          anchorMessageId,
        });
        touchSession(sessionId);
        void listProductionWorkOrderCandidates(sessionId, candidateQuery)
          .then((rows) => {
            const normalizedRows = rows
              .map((item) => normalizeProductionWorkOrderCandidate(item))
              .filter((item): item is WorkOrderCandidateRow => Boolean(item));
            setWorkOrderGenerationPanel((current) => ({
              ...current,
              candidates: normalizedRows,
            }));
          })
          .catch(() => {
            // 生成成功后的刷新失败不覆盖提交结果。
          });
      })
      .catch((error: unknown) => {
        setWorkOrderGenerationPanel((current) => ({
          ...current,
          submitting: false,
          error: error instanceof Error ? error.message : "生产工单生成失败。",
        }));
      });
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();
    if (!content || busy || uploadingFile) {
      return;
    }
    setDraft("");
    if (todoOnly) {
      void openTodoInputInChat(content, pendingAttachments);
      return;
    }
    const pendingMoldNo = !pendingAttachments.length ? extractMoldNoFromText(content) : null;
    const shouldUsePendingMoldOutsource =
      Boolean(pendingMoldNo) &&
      isBareMoldNoText(content) &&
      (pendingMoldOutsourcePromptRef.current ||
        readStoredMoldOutsourcePrompt(sessionId) ||
        hasRecentMoldOutsourcePrompt(messagesRef.current) ||
        hasRecentMoldWholeOutsourceContext(messagesRef.current));
    if (pendingMoldNo && shouldUsePendingMoldOutsource) {
      appendLocalMessage("user", content);
      setPendingMoldOutsourcePromptValue(false);
      openMoldWholeOutsourceConfirmation(pendingMoldNo);
      return;
    }
    const workOrderMode = workOrderGenerationEnabled ? workOrderGenerationIntentMode(content) : null;
    if (workOrderMode === "direct") {
      void directGenerateProductionWorkOrders(content);
      return;
    }
    if (workOrderMode === "preview") {
      openProductionWorkOrderGenerationPanel(content, "inline");
      return;
    }
    dismissWorkOrderGenerationPanelForMessage(content);
    queuePreparedMessage(content, pendingAttachments);
  }

  function handleAttachClick() {
    fileInputRef.current?.click();
  }

  function handleRemoveAttachment(index: number) {
    setPendingAttachments((current) => current.filter((_, itemIndex) => itemIndex !== index));
  }

  function setMoldZipDisplayPercentValue(value: number) {
    const normalized = Math.min(100, Math.max(0, Number(value) || 0));
    moldZipDisplayPercentRef.current = normalized;
    setMoldZipDisplayPercent(normalized);
  }

  function clearMoldZipProgressAnimationTimer() {
    if (moldZipProgressAnimationTimerRef.current !== null) {
      window.clearInterval(moldZipProgressAnimationTimerRef.current);
      moldZipProgressAnimationTimerRef.current = null;
    }
  }

  function syncMoldZipProgressPercent(target: number, options: { immediate?: boolean } = {}) {
    const { immediate = false } = options;
    const normalizedTarget = Math.min(100, Math.max(0, Number(target) || 0));
    clearMoldZipProgressAnimationTimer();

    if (immediate || normalizedTarget <= moldZipDisplayPercentRef.current) {
      setMoldZipDisplayPercentValue(normalizedTarget);
      return;
    }

    moldZipProgressAnimationTimerRef.current = window.setInterval(() => {
      const current = moldZipDisplayPercentRef.current;
      const delta = normalizedTarget - current;
      if (delta <= 0.03) {
        setMoldZipDisplayPercentValue(normalizedTarget);
        clearMoldZipProgressAnimationTimer();
        return;
      }

      const step = Math.max(0.05, Math.min(0.35, delta / 60));
      setMoldZipDisplayPercentValue(
        Math.min(
          normalizedTarget,
          Math.round((current + step) * 10) / 10,
        ),
      );
    }, 50);
  }

  function clearMoldZipPollTimer() {
    if (moldZipPollTimerRef.current !== null) {
      window.clearTimeout(moldZipPollTimerRef.current);
      moldZipPollTimerRef.current = null;
    }
  }

  function notifyMoldZipCompletion(progress: MoldZipProgress) {
    if (!isMoldZipImportFinished(progress.status)) {
      return;
    }
    const notifyKey = `${progress.taskId ?? progress.moldNo ?? progress.zipFileName ?? "mold-zip"}:${progress.status}`;
    if (moldZipCompletionNotifiedRef.current === notifyKey) {
      return;
    }
    moldZipCompletionNotifiedRef.current = notifyKey;

    const moldName = progress.moldNo || progress.zipFileName || "模具 ZIP";
    if (progress.status === "completed") {
      appendLocalAssistantMessage(
        `${moldName} 导入成功，ERP 的模具管理和零件管理已生成结果；已补齐 ${progress.successPartCount}/${progress.totalJsonFiles} 个零件。`,
        "模具ZIP导入",
      );
      return;
    }
    if (progress.status === "partial_failed") {
      appendLocalAssistantMessage(
        `${moldName} 已部分导入，ERP 已写入成功的模具和零件结果；失败 ${progress.failedPartCount} 个，需查看失败摘要后处理。`,
        "模具ZIP导入",
      );
      return;
    }
    appendLocalAssistantMessage(
      `${moldName} 导入失败：${progress.errorSummary || "后台任务未完成，请查看导入进度卡片。"}`,
      "模具ZIP导入",
    );
  }

  function scheduleMoldZipPoll(progress: MoldZipProgress) {
    const taskId = progress.taskId;
    if (!taskId) {
      return;
    }
    const interval = moldZipPollInterval(progress);
    if (interval <= 0) {
      notifyMoldZipCompletion(progress);
      return;
    }
    clearMoldZipPollTimer();
    moldZipPollTimerRef.current = window.setTimeout(() => {
      void pollMoldZipImportTask(taskId, progress);
    }, interval);
  }

  async function pollMoldZipImportTask(taskId: string, fallback: MoldZipProgress) {
    try {
      const task = await getProductionMoldZipImportTask(sessionId, taskId);
      const next = normalizeMoldZipProgress(task, fallback);
      setMoldZipProgress(next);
      touchSession(sessionId);
      if (isMoldZipImportFinished(next.status)) {
        clearMoldZipPollTimer();
        notifyMoldZipCompletion(next);
        return;
      }
      scheduleMoldZipPoll(next);
    } catch (error) {
      clearMoldZipPollTimer();
      const failed = normalizeMoldZipProgress(null, {
        ...fallback,
        status: "failed",
        currentStage: "failed",
        errorSummary: error instanceof Error ? error.message : "模具 ZIP 导入进度读取失败。",
      });
      setMoldZipProgress(failed);
      notifyMoldZipCompletion(failed);
    }
  }

  async function uploadProductionMoldZip(file: File) {
    if (!file.name.toLowerCase().endsWith(".zip")) {
      appendLocalAssistantMessage("仅支持上传 ZIP 文件。", "模具ZIP导入");
      return;
    }

    clearMoldZipPollTimer();
    const uploadingProgress = normalizeMoldZipProgress(null, {
      status: "uploading",
      currentStage: "uploading",
      zipFileName: file.name,
    });
    setMoldZipProgress(uploadingProgress);
    const task = await importProductionMoldZip(sessionId, file);
    const next = normalizeMoldZipProgress(task, {
      ...uploadingProgress,
      status: "pending",
      currentStage: "pending",
    });
    if (!next.taskId) {
      throw new Error("模具 ZIP 导入接口没有返回任务 ID。");
    }
    setMoldZipProgress(next);
    touchSession(sessionId);
    scheduleMoldZipPoll(next);
  }

  async function uploadProductionCostSheet(file: File) {
    const normalizedName = file.name.toLowerCase();
    if (!normalizedName.endsWith(".xlsx") && !normalizedName.endsWith(".xls")) {
      appendLocalAssistantMessage("核算清单仅支持上传 .xlsx 或 .xls 文件。", "核算清单预览");
      return;
    }
    const response = await previewProductionCostSheet(sessionId, file);
    const responseRecord = getRecord(response) ?? {};
    const messageRecord = getRecord(responseRecord.message);
    const messageId = getString(responseRecord.messageId) ?? getString(messageRecord?.id) ?? "";
    const preview = normalizeCostSheetPreview(response, file.name, messageId);
    if (messageId) {
      setCostSheetPreviewsByMessageId((current) => ({
        ...current,
        [messageId]: preview,
      }));
    }
    touchSession(sessionId);
  }

  async function uploadDesignSheet(file: File) {
    const uploadSheetType = designUploadSheetTypeForFile(file, designSheetType);
    if (todoOnly) {
      const uploadTitle = `${designUploadActionLabel(uploadSheetType)}: ${file.name}`;
      const session = await createSession(
        uploadTitle,
        effectiveRoleResidentKey
          ? {
              roleContextKey: effectiveRoleResidentKey,
              roleContextLabel: effectiveRoleLabel,
              roleContextTitle:
                getString(effectiveSessionState?.roleResidentTitle) ??
                getString(effectiveSessionState?.roleContextTitle) ??
                undefined,
            }
          : {},
      );
      addSession({
        sessionId: session.session_id,
        title: session.title ?? uploadTitle,
        roleResidentKey: effectiveRoleResidentKey || undefined,
        conversationKind: "chat",
        updatedAt: session.updatedAt ?? session.createdAt ?? new Date().toISOString(),
      });
      await parseProcurementDesignUpload(session.session_id, file, uploadSheetType);
      touchSession(session.session_id);
      router.push(currentRoleSessionPath(session.session_id));
      return;
    }

    try {
      await parseProcurementDesignUpload(sessionId, file, uploadSheetType);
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
    });
    await parseProcurementDesignUpload(resident.session_id, file, uploadSheetType);
    touchSession(resident.session_id);
    router.replace(replaceSessionIdInCurrentUrl(resident.session_id));
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }
    if (designUploadEnabled) {
      setDesignSheetType(designUploadSheetTypeForFile(file, designSheetType));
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
      return;
    }
    if (moldZipUploadEnabled) {
      setUploadingFile(true);
      const currentProductionUploadType = productionUploadType;
      const uploadTask =
        currentProductionUploadType === "cost_sheet"
          ? uploadProductionCostSheet(file)
          : uploadProductionMoldZip(file);
      void uploadTask
        .catch((error: unknown) => {
          const message =
            error instanceof Error
              ? error.message
              : currentProductionUploadType === "cost_sheet"
                ? "核算清单预览请求失败。"
                : "模具 ZIP 导入请求失败。";
          if (currentProductionUploadType === "mold_zip") {
            setMoldZipProgress(
              normalizeMoldZipProgress(null, {
                status: "failed",
                currentStage: "failed",
                zipFileName: file.name,
                errorSummary: message,
              }),
            );
          }
          appendLocalAssistantMessage(message, currentProductionUploadType === "cost_sheet" ? "核算清单预览" : "模具ZIP导入");
        })
        .finally(() => setUploadingFile(false));
    }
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

  function openEmbeddedOutsourceChoiceCard(values: Record<string, unknown>) {
    const outsourceRows = getRecordArray(values.outsourceRows);
    if (!outsourceRows.length) {
      appendLocalAssistantMessage("当前预排方案没有可选择的委外建议或委外工序。", "委外选择预览");
      return;
    }
    const supplierCandidates = getRecordArray(values.supplierCandidates);
    const title = getString(values.title) ?? "预排产方案";
    const supplierError = getString(values.supplierError);
    const outsourceOptions = outsourceRows.slice(0, 50).map((row, index) => {
      const target = String(row.target ?? `委外工序 ${index + 1}`);
      const windowText = String(row.window ?? "-");
      const reason = String(row.reason ?? "-");
      const value = String(row.key ?? target);
      return {
        label: target,
        value,
        description: `${windowText}；${reason}`,
      };
    });
    const selectedOutsourceKeys = outsourceOptions.map((option) => String(option.value)).filter(Boolean);
    const supplierOptions = [
      { label: supplierError ? `暂不指定供应商（${supplierError}）` : "暂不指定供应商", value: "" },
      ...supplierCandidates.slice(0, 100).map((supplier) => {
        const name = String(supplier.name ?? "-");
        const code = String(supplier.code ?? "").trim();
        const type = String(supplier.type ?? "supplier") === "outsource" ? "委外加工商" : "供应商";
        return {
          label: code ? `${name}（${code}）` : name,
          value: String(supplier.id ?? name),
          description: type,
        };
      }),
    ];
    const interaction: InteractionRequest = {
      id: `embedded-outsource-choice-${Date.now()}`,
      type: "form",
      actionType: "embedded.outsource.choose",
      title: "选择委外处理",
      message: "先记录人工选择；如选择接受建议，会继续打开委外确认卡。确认前不会写入排产系统。",
      riskLevel: "medium",
      submitLabel: "记录选择（不落库）",
      values: {
        title,
        sessionId: values.sessionId,
        outsourceRows,
        supplierCandidates,
        decision: "accept",
        outsourceKey: String(outsourceOptions[0]?.value ?? ""),
        selectedOutsourceKeys,
        supplierId: "",
        reason: "",
      },
      schema: [
        {
          name: "decision",
          label: "处理方式",
          type: "select",
          options: [
            { label: "接受委外建议", value: "accept" },
            { label: "暂不委外", value: "ignore" },
            { label: "待人工复核", value: "review" },
          ],
        },
        {
          name: "selectedOutsourceKeys",
          label: "委外工序",
          type: "checkbox-group",
          options: outsourceOptions,
        },
        {
          name: "supplierId",
          label: "候选供应商",
          type: "select",
          options: supplierOptions,
        },
        {
          name: "reason",
          label: "处理原因",
          type: "textarea",
        },
      ],
    };
    appendLocalAssistantMessage(
      `已列出 ${outsourceRows.length} 条委外建议/委外工序，可先选择处理意见。当前仅记录预览，不写入排产系统。`,
      "委外选择预览",
      undefined,
      interaction,
    );
  }

  function openSchedulingViewCard(view: "gantt" | "machine_schedule" | "urgent_order", content: string) {
    const title = view === "gantt" ? "甘特图" : view === "machine_schedule" ? "机台排程" : "紧急插单";
    const submitLabel = view === "gantt" ? "打开甘特图" : view === "machine_schedule" ? "打开机台排程" : "打开紧急插单";
    const machine = view === "machine_schedule" ? extractSchedulingMachineFromText(content) : null;
    const query =
      view === "machine_schedule"
        ? {
            ...schedulingContext,
            ...(machine ? { resource: machine, machine } : {}),
            fromAgent: "1",
            readOnly: "1",
          }
        : view === "gantt"
          ? {
              ...schedulingContext,
              fromAgent: "1",
              readOnly: "1",
            }
        : {
            ...schedulingContext,
            fromAgent: "1",
          };
    const message =
      view === "urgent_order"
        ? "将在当前页面打开紧急插单弹窗，请在弹窗内确认后再提交。"
        : "将在当前页面打开只读查看窗口，不会提交排产调整。";
    const interaction: InteractionRequest = {
      id: `scheduling-view-open-${view}-${Date.now()}`,
      type: "form",
      actionType: "scheduling.view.open",
      title: `${view === "urgent_order" ? "打开" : "查看"}${title}`,
      message,
      riskLevel: "low",
      submitLabel,
      values: {
        view,
        title,
        query,
      },
    };
    appendLocalAssistantMessage(
      `可以，点击下方按钮即可在弹窗中${view === "urgent_order" ? "打开" : "查看"}${title}。`,
      "排产查看",
      undefined,
      interaction,
    );
  }

  function openSchedulingViewDialog(values: Record<string, unknown>) {
    const view = getString(values.view);
    if (
      view !== "gantt" &&
      view !== "machine_schedule" &&
      view !== "outsource_batch" &&
      view !== "exception_report" &&
      view !== "urgent_order" &&
      view !== "route_adjustment"
    ) {
      appendLocalAssistantMessage("暂不支持这个排产视图。", "排产查看");
      return;
    }
    const title =
      getString(values.title) ??
      (view === "gantt"
        ? "甘特图"
        : view === "machine_schedule"
          ? "机台排程"
          : view === "exception_report"
            ? "异常上报"
            : view === "urgent_order"
              ? "紧急插单"
              : view === "route_adjustment"
                ? "工艺路线调整"
                : "批次委外");
    const query = getRecord(values.query) ?? {};
    if (typeof window !== "undefined" && window.parent && window.parent !== window) {
      window.parent.postMessage(
        {
          type: "agent.schedulingViewRequest",
          view,
          title,
          query,
        },
        "*",
      );
      return;
    }
    appendLocalAssistantMessage("当前不在 management-system 内嵌会话中，无法打开排产弹窗。", "排产查看");
  }

  function exceptionTypeOptions() {
    return [
      { label: "机台故障", value: "machine_fault" },
      { label: "刀具异常", value: "tool_broken" },
      { label: "刀具不兼容", value: "tool_incompatible" },
      { label: "物料短缺", value: "material_short" },
      { label: "工序延期", value: "delay" },
      { label: "质量异常", value: "quality_issue" },
      { label: "零件报废", value: "scrap" },
      { label: "零件返修", value: "rework" },
      { label: "其他异常", value: "other_issue" },
    ];
  }

  function exceptionLevelOptions() {
    return [
      { label: "一般", value: "normal" },
      { label: "重要", value: "important" },
      { label: "紧急", value: "urgent" },
    ];
  }

  function outsourceExceptionTypeOptions() {
    return [
      { label: "委外延期", value: "outsourcing_delay" },
      { label: "委外质量异常", value: "outsourcing_quality_issue" },
      { label: "委外单据异常", value: "outsourcing_issue" },
      { label: "其他异常", value: "other_issue" },
    ];
  }

  function procurementExceptionTypeOptions() {
    return [
      { label: "采购交期异常", value: "purchase_delay" },
      { label: "供应商报价异常", value: "purchase_quote_issue" },
      { label: "采购质量异常", value: "purchase_quality_issue" },
      { label: "供应商响应异常", value: "supplier_response_issue" },
      { label: "物料短缺", value: "material_short" },
      { label: "其他采购异常", value: "purchase_issue" },
    ];
  }

  function outsourceHandleTypeOptions() {
    return [
      { label: "人工跟进", value: "manual_followup" },
      { label: "自动排产", value: "auto_schedule" },
      { label: "生产工单重排", value: "work_order_reschedule" },
    ];
  }

  function outsourceSourceModuleOptions() {
    return [
      { label: "委外订单", value: "委外订单" },
      { label: "委外供应商", value: "委外供应商" },
      { label: "委外回厂", value: "委外回厂" },
    ];
  }

  function exceptionOptionLabel(
    options: Array<{ label: string; value: string }>,
    value: unknown,
  ) {
    const text = getString(value) ?? "";
    return options.find((item) => item.value === text)?.label ?? text ?? "-";
  }

  function uniqueInteractionOptions(options: InteractionOption[]) {
    const seen = new Set<string>();
    return options.filter((option) => {
      const value = getString(option.value);
      if (!value) {
        return false;
      }
      const key = value.trim().toUpperCase();
      if (seen.has(key)) {
        return false;
      }
      seen.add(key);
      return true;
    });
  }

  function workOrderInteractionOptions(rows: ManagementWorkOrderRow[]) {
    return uniqueInteractionOptions(
      rows
        .filter((row) => row.orderNo)
        .map((row) => ({
          label: row.orderNo,
          value: row.orderNo,
        })),
    );
  }

  function schedulingOrderInteractionOptions(orders: string[]) {
    return uniqueInteractionOptions(
      orders
        .filter(Boolean)
        .map((orderNo) => ({
          label: orderNo,
          value: orderNo,
        })),
    );
  }

  function moldInteractionOptions(rows: ManagementMoldRow[]) {
    return uniqueInteractionOptions(
      rows
        .filter((row) => row.moldNo)
        .map((row) => ({
          label: row.moldNo,
          value: row.moldNo,
        })),
    );
  }

  function entrustProjectInteractionOptions(rows: ManagementEntrustProjectRow[]) {
    return uniqueInteractionOptions(
      rows
        .filter((row) => row.projectNo)
        .map((row) => ({
          label: [row.projectNo, row.projectName].filter(Boolean).join(" / "),
          value: row.projectNo,
        })),
    );
  }

  function entrustOrderInteractionOptions(rows: ManagementEntrustOrderRow[]) {
    return uniqueInteractionOptions(
      rows
        .filter((row) => row.orderNo)
        .map((row) => ({
          label: [row.orderNo, row.supplierName, row.projectNo].filter(Boolean).join(" / "),
          value: row.orderNo,
        })),
    );
  }

  function procurementOrderInteractionOptions(rows: ProcurementPurchaseOrder[]) {
    return uniqueInteractionOptions(
      rows
        .filter((row) => row.orderNo || row.requestNo || row.externalOrderId)
        .map((row) => {
          const value = row.orderNo || row.externalOrderId || row.requestNo || row.id;
          return {
            label: [purchaseOrderDisplayLabel(row), row.status].filter(Boolean).join(" / "),
            value,
          };
        }),
    );
  }

  function procurementOrderLinkedValues(rows: ProcurementPurchaseOrder[]) {
    const linked: Record<string, Record<string, unknown>> = {};
    rows.forEach((row) => {
      const value = row.orderNo || row.externalOrderId || row.requestNo || row.id;
      if (!value) {
        return;
      }
      const groups = purchaseWorkbenchGroupsFromOrder(row);
      const firstGroup = groups[0];
      const firstDetail = firstGroup?.details[0];
      linked[value] = {
        purchaseOrderNo: value,
        relatedDocNo: value,
        relatedDocType: "purchase_order",
        ...(row.requestNo ? { requestNo: row.requestNo } : {}),
        ...(firstGroup?.projectLabel && firstGroup.projectLabel !== "-" ? { projectNo: firstGroup.projectLabel } : {}),
        ...(firstGroup?.moldNo ? { moldNo: firstGroup.moldNo } : {}),
        ...(firstDetail?.partNo ? { partNo: firstDetail.partNo, objectType: "part", objectNo: firstDetail.partNo } : {}),
        ...(firstGroup?.supplierName ? { affectedResource: firstGroup.supplierName } : {}),
      };
    });
    return linked;
  }

  function entrustOrderLinkedValues(rows: ManagementEntrustOrderRow[]) {
    const linked: Record<string, Record<string, string>> = {};
    rows.forEach((row) => {
      if (!row.orderNo) {
        return;
      }
      linked[row.orderNo] = {
        ...(row.projectNo ? { projectNo: row.projectNo } : {}),
        ...(row.moldNo ? { moldNo: row.moldNo } : {}),
        ...(row.partNo ? { partNo: row.partNo } : {}),
        ...(row.supplierName ? { affectedResource: row.supplierName } : {}),
      };
    });
    return linked;
  }

  function normalizeEntrustProjectKey(value: string | null | undefined) {
    return String(value ?? "").trim().toUpperCase();
  }

  function entrustOrderScopeItems(order: ManagementEntrustOrderRow): EntrustScopeItem[] {
    if (order.scopeItems?.length) {
      return order.scopeItems.filter((item) => item.moldNo || item.partNo);
    }
    if (order.moldNo || order.partNo) {
      return [{ moldNo: order.moldNo, partNo: order.partNo, partName: order.partName }];
    }
    return [];
  }

  function mergeEntrustScopeItems(...groups: EntrustScopeItem[][]): EntrustScopeItem[] {
    const seen = new Set<string>();
    const merged: EntrustScopeItem[] = [];
    groups.flat().forEach((item) => {
      const key = `${item.moldNo}|${item.partNo}`.toUpperCase();
      if (!key || key === "|" || seen.has(key)) {
        return;
      }
      seen.add(key);
      merged.push(item);
    });
    return merged;
  }

  function entrustScopeMoldOptionsFromItems(items: EntrustScopeItem[]): InteractionOption[] {
    return uniqueInteractionOptions(
      items
        .filter((item) => item.moldNo)
        .map((item) => ({ label: item.moldNo, value: item.moldNo })),
    );
  }

  function entrustScopePartOptionsFromItems(items: EntrustScopeItem[], moldNo?: string | null): InteractionOption[] {
    const normalizedMold = moldNo?.trim().toUpperCase();
    const scoped = normalizedMold
      ? items.filter((item) => !item.moldNo || item.moldNo.toUpperCase() === normalizedMold)
      : items;
    return uniqueInteractionOptions(
      scoped
        .filter((item) => item.partNo)
        .map((item) => ({
          label: [item.partNo, item.partName].filter(Boolean).join(" / "),
          value: item.partNo,
        })),
    );
  }

  function buildEntrustProjectScopeMap(
    projects: ManagementEntrustProjectRow[],
    orders: ManagementEntrustOrderRow[],
    projectPartsMap: Record<string, EntrustScopeItem[]>,
  ): Record<string, EntrustScopeItem[]> {
    const map: Record<string, EntrustScopeItem[]> = {};
    projects.forEach((project) => {
      const key = normalizeEntrustProjectKey(project.projectNo);
      if (key) {
        map[key] = [];
      }
    });
    orders.forEach((order) => {
      const key = normalizeEntrustProjectKey(order.projectNo);
      if (!key) {
        return;
      }
      map[key] = mergeEntrustScopeItems(map[key] ?? [], entrustOrderScopeItems(order));
    });
    Object.entries(projectPartsMap).forEach(([projectNo, items]) => {
      const key = normalizeEntrustProjectKey(projectNo);
      if (!key || !items.length) {
        return;
      }
      map[key] = map[key]?.length ? mergeEntrustScopeItems(map[key], items) : mergeEntrustScopeItems(items);
    });
    return map;
  }

  function entrustProjectLinkedValues(
    projects: ManagementEntrustProjectRow[],
    orders: ManagementEntrustOrderRow[],
    scopesByProject: Record<string, EntrustScopeItem[]>,
  ) {
    const linked: Record<string, Record<string, string>> = {};
    projects.forEach((project) => {
      if (!project.projectNo) {
        return;
      }
      const key = normalizeEntrustProjectKey(project.projectNo);
      const projectOrders = orders.filter(
        (row) => normalizeEntrustProjectKey(row.projectNo) === key,
      );
      const scope = scopesByProject[key] ?? [];
      const patch: Record<string, string> = {};
      if (projectOrders.length === 1) {
        patch.relatedDocNo = projectOrders[0].orderNo;
        if (projectOrders[0].supplierName) {
          patch.affectedResource = projectOrders[0].supplierName;
        }
      }
      if (scope.length === 1) {
        if (scope[0].moldNo) {
          patch.moldNo = scope[0].moldNo;
        }
        if (scope[0].partNo) {
          patch.partNo = scope[0].partNo;
        }
      }
      if (Object.keys(patch).length) {
        linked[project.projectNo] = patch;
      }
    });
    return linked;
  }

  function entrustMoldLinkedValues(
    scopesByProject: Record<string, EntrustScopeItem[]>,
    projects: ManagementEntrustProjectRow[],
  ) {
    const linked: Record<string, Record<string, string>> = {};
    const moldProjects = new Map<string, { moldNo: string; projectNos: string[]; items: EntrustScopeItem[] }>();
    Object.entries(scopesByProject).forEach(([projectKey, items]) => {
      const project = projects.find((row) => normalizeEntrustProjectKey(row.projectNo) === projectKey);
      if (!project?.projectNo) {
        return;
      }
      items.forEach((item) => {
        if (!item.moldNo) {
          return;
        }
        const moldKey = item.moldNo.toUpperCase();
        const existing = moldProjects.get(moldKey) ?? { moldNo: item.moldNo, projectNos: [], items: [] };
        if (!existing.projectNos.includes(project.projectNo)) {
          existing.projectNos.push(project.projectNo);
        }
        existing.items.push(item);
        moldProjects.set(moldKey, existing);
      });
    });
    moldProjects.forEach((entry) => {
      const patch: Record<string, string> = {};
      if (entry.projectNos.length === 1) {
        patch.projectNo = entry.projectNos[0];
      }
      const partsForMold = entry.items.filter((item) => item.partNo);
      if (partsForMold.length === 1) {
        patch.partNo = partsForMold[0].partNo;
      }
      if (Object.keys(patch).length) {
        linked[entry.moldNo] = patch;
      }
    });
    return linked;
  }

  function entrustOrderOptionGroupsByProject(
    rows: ManagementEntrustOrderRow[],
    currentValue: unknown,
  ) {
    const groups: Record<string, InteractionOption[]> = {
      "": selectInteractionOptions(
        entrustOrderInteractionOptions(rows),
        currentValue,
        "请选择委外单",
      ),
    };
    const projectNos = uniqueInteractionOptions(
      rows
        .filter((row) => row.projectNo)
        .map((row) => ({ label: row.projectNo, value: row.projectNo })),
    );
    projectNos.forEach((project) => {
      const projectNo = getString(project.value);
      if (!projectNo) {
        return;
      }
      const scoped = rows.filter(
        (row) => normalizeEntrustProjectKey(row.projectNo) === normalizeEntrustProjectKey(projectNo),
      );
      groups[projectNo] = selectInteractionOptions(
        entrustOrderInteractionOptions(scoped),
        currentValue,
        "请选择委外单",
      );
    });
    return groups;
  }

  function entrustMoldOptionGroups(
    orders: ManagementEntrustOrderRow[],
    scopesByProject: Record<string, EntrustScopeItem[]>,
    projects: ManagementEntrustProjectRow[],
    currentValue: unknown,
  ) {
    const groups: Record<string, InteractionOption[]> = {};
    const allItems = mergeEntrustScopeItems(...Object.values(scopesByProject));
    groups[""] = selectInteractionOptions(
      entrustScopeMoldOptionsFromItems(allItems).map((option) => {
        const moldNo = getString(option.value);
        if (!moldNo) {
          return option;
        }
        const relatedProjects = projects.filter((project) => {
          const scope = scopesByProject[normalizeEntrustProjectKey(project.projectNo)] ?? [];
          return scope.some((item) => item.moldNo.toUpperCase() === moldNo.toUpperCase());
        });
        return {
          label:
            relatedProjects.length === 1
              ? [moldNo, relatedProjects[0].projectNo].filter(Boolean).join(" / ")
              : moldNo,
          value: moldNo,
        };
      }),
      currentValue,
      "请选择模具",
    );
    projects.forEach((project) => {
      if (!project.projectNo) {
        return;
      }
      const scope = scopesByProject[normalizeEntrustProjectKey(project.projectNo)] ?? [];
      groups[project.projectNo] = selectInteractionOptions(
        entrustScopeMoldOptionsFromItems(scope),
        currentValue,
        "请选择模具",
      );
    });
    orders.forEach((row) => {
      if (!row.orderNo) {
        return;
      }
      groups[row.orderNo] = selectInteractionOptions(
        entrustScopeMoldOptionsFromItems(entrustOrderScopeItems(row)),
        currentValue,
        "请选择模具",
      );
    });
    return groups;
  }

  function entrustPartOptionGroups(
    orders: ManagementEntrustOrderRow[],
    scopesByProject: Record<string, EntrustScopeItem[]>,
    projects: ManagementEntrustProjectRow[],
    currentValue: unknown,
    currentMoldNo?: string | null,
  ) {
    const groups: Record<string, InteractionOption[]> = {};
    const allItems = mergeEntrustScopeItems(...Object.values(scopesByProject));
    groups[""] = selectInteractionOptions(
      entrustScopePartOptionsFromItems(allItems, currentMoldNo),
      currentValue,
      "请选择零件",
    );
    projects.forEach((project) => {
      if (!project.projectNo) {
        return;
      }
      const scope = scopesByProject[normalizeEntrustProjectKey(project.projectNo)] ?? [];
      groups[project.projectNo] = selectInteractionOptions(
        entrustScopePartOptionsFromItems(scope, currentMoldNo),
        currentValue,
        "请选择零件",
      );
    });
    orders.forEach((row) => {
      if (!row.orderNo) {
        return;
      }
      groups[row.orderNo] = selectInteractionOptions(
        entrustScopePartOptionsFromItems(entrustOrderScopeItems(row), currentMoldNo),
        currentValue,
        "请选择零件",
      );
    });
    return groups;
  }

  function applyEntrustScopeDefaults(
    values: Record<string, unknown>,
    orders: ManagementEntrustOrderRow[],
    scopesByProject: Record<string, EntrustScopeItem[]>,
  ) {
    const projectKey = normalizeEntrustProjectKey(getString(values.projectNo));
    const projectOrders = projectKey
      ? orders.filter((row) => normalizeEntrustProjectKey(row.projectNo) === projectKey)
      : [];
    if (!getString(values.relatedDocNo) && projectOrders.length === 1) {
      values.relatedDocNo = projectOrders[0].orderNo;
      if (!getString(values.affectedResource) && projectOrders[0].supplierName) {
        values.affectedResource = projectOrders[0].supplierName;
      }
    }
    const orderNo = getString(values.relatedDocNo);
    const matchedOrder = orderNo ? orders.find((row) => row.orderNo === orderNo) : undefined;
    const scope = projectKey ? scopesByProject[projectKey] ?? [] : [];
    const activeScope = matchedOrder ? entrustOrderScopeItems(matchedOrder) : scope;
    if (!getString(values.moldNo) && activeScope.length === 1 && activeScope[0].moldNo) {
      values.moldNo = activeScope[0].moldNo;
    }
    const moldNo = getString(values.moldNo);
    const partCandidates = moldNo
      ? activeScope.filter(
          (item) => !item.moldNo || item.moldNo.toUpperCase() === moldNo.toUpperCase(),
        )
      : activeScope;
    if (!getString(values.partNo) && partCandidates.length === 1 && partCandidates[0].partNo) {
      values.partNo = partCandidates[0].partNo;
    }
    return values;
  }

  function partInteractionOptions(workOrderRows: ManagementWorkOrderRow[], fallbackPartRows: ManagementPartRow[]) {
    const workOrderPartOptions = workOrderRows
      .filter((row) => row.partNo)
      .map((row) => ({
        label: [row.partNo, row.partName].filter(Boolean).join(" / "),
        value: row.partNo,
      }));
    if (workOrderPartOptions.length > 0) {
      return uniqueInteractionOptions(workOrderPartOptions);
    }
    return uniqueInteractionOptions(
      fallbackPartRows
        .filter((row) => row.partNo)
        .map((row) => ({
          label: [row.partNo, row.partName].filter(Boolean).join(" / "),
          value: row.partNo,
        })),
    );
  }

  function equipmentInteractionOptions(rows: ManagementEquipmentRow[]) {
    return uniqueInteractionOptions(
      rows
        .filter((row) => row.equipmentCode)
        .map((row) => ({
          label: [row.equipmentCode, row.equipmentName].filter(Boolean).join(" / "),
          value: row.equipmentCode,
        })),
    );
  }

  function selectInteractionOptions(
    options: InteractionOption[],
    currentValue: unknown,
    placeholder: string,
  ) {
    const current = getString(currentValue);
    const normalizedCurrent = current?.trim().toUpperCase();
    const hasCurrent =
      normalizedCurrent &&
      options.some((option) => getString(option.value)?.trim().toUpperCase() === normalizedCurrent);
    return [
      { label: placeholder, value: "" },
      ...uniqueInteractionOptions([
        ...(current && !hasCurrent ? [{ label: current, value: current }] : []),
        ...options,
      ]),
    ];
  }

  function singleSelectInteractionOptions(currentValue: unknown, placeholder: string, label?: string | null) {
    const value = getString(currentValue);
    return [
      { label: placeholder, value: "" },
      ...(value ? [{ label: label || value, value }] : []),
    ];
  }

  function workOrderLinkedValues(rows: ManagementWorkOrderRow[]) {
    const linked: Record<string, Record<string, unknown>> = {};
    rows.forEach((row) => {
      if (!row.orderNo) {
        return;
      }
      linked[row.orderNo] = {
        ...(row.moldNo ? { moldNo: row.moldNo } : {}),
        ...(row.partNo ? { partNo: row.partNo } : {}),
      };
    });
    return linked;
  }

  function moldOptionGroupsByWorkOrder(
    rows: ManagementWorkOrderRow[],
    fallbackOptions: InteractionOption[],
    currentValue: unknown,
  ) {
    const groups: Record<string, InteractionOption[]> = {
      "": selectInteractionOptions(fallbackOptions, currentValue, "请选择模具"),
    };
    rows.forEach((row) => {
      if (!row.orderNo) {
        return;
      }
      groups[row.orderNo] = singleSelectInteractionOptions(row.moldNo, "请选择模具");
    });
    return groups;
  }

  function partOptionGroupsByWorkOrder(
    rows: ManagementWorkOrderRow[],
    fallbackOptions: InteractionOption[],
    currentValue: unknown,
  ) {
    const groups: Record<string, InteractionOption[]> = {
      "": selectInteractionOptions(fallbackOptions, currentValue, "请选择零件"),
    };
    rows.forEach((row) => {
      if (!row.orderNo) {
        return;
      }
      groups[row.orderNo] = singleSelectInteractionOptions(
        row.partNo,
        "请选择零件",
        [row.partNo, row.partName].filter(Boolean).join(" / "),
      );
    });
    return groups;
  }

  function currentLocalDateTimeMinute() {
    const now = new Date();
    const pad = (value: number) => String(value).padStart(2, "0");
    return [
      `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`,
      `${pad(now.getHours())}:${pad(now.getMinutes())}`,
    ].join("T");
  }

  function supplierOrderRecordPayload(order: ProcurementOrderAssignment) {
    return getRecord(order.order?.payload) ?? {};
  }

  function supplierOrderDetailRows(order: ProcurementOrderAssignment) {
    const orderPayload = supplierOrderRecordPayload(order);
    const rows =
      Array.isArray(order.payload.details)
        ? order.payload.details
        : Array.isArray(order.payload.groupDetails)
          ? order.payload.groupDetails
          : Array.isArray(orderPayload.details)
            ? orderPayload.details
            : [];
    return rows.filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === "object");
  }

  function supplierOrderNo(order: ProcurementOrderAssignment) {
    return getString(order.payload.orderNo ?? order.order?.orderNo) ?? "当前采购单";
  }

  function supplierOrderDeliveryDate(order: ProcurementOrderAssignment) {
    const orderPayload = supplierOrderRecordPayload(order);
    const awardPayload = getRecord(order.payload.awardPayload) ?? {};
    const keys = [
      "deliveryDate",
      "delivery_date",
      "deliveryDueAt",
      "delivery_due_at",
      "expectedDate",
      "expected_date",
      "requiredDeliveryDate",
      "required_delivery_date",
    ];
    for (const source of [order.payload, awardPayload, orderPayload]) {
      for (const key of keys) {
        const value = getString(source[key]);
        if (value) {
          return value;
        }
      }
    }
    return "";
  }

  function supplierOrderFirstDetail(order: ProcurementOrderAssignment) {
    return supplierOrderDetailRows(order)[0] ?? {};
  }

  function supplierOrderTimelineAnchorSeq(order: ProcurementOrderAssignment) {
    if (supplierOrderSession?.id === order.id) {
      return Number.MAX_SAFE_INTEGER - 9_000;
    }
    const orderNo = supplierOrderNo(order);
    const item = supplierOrderTimelineItems.find(
      (candidate) =>
        candidate.id === order.id ||
        candidate.order.id === order.id ||
        candidate.order.purchaseOrderId === order.purchaseOrderId ||
        (orderNo && supplierOrderNo(candidate.order) === orderNo),
    );
    return item?.seq ?? null;
  }

  function supplierOrderDefaultExceptionValues(order: ProcurementOrderAssignment) {
    const orderPayload = supplierOrderRecordPayload(order);
    const detail = supplierOrderFirstDetail(order);
    const materialName =
      getString(detail.materialName ?? detail.material_name ?? detail.partName ?? detail.part_name) ?? "";
    const materialNo = getString(detail.materialNo ?? detail.material_no ?? detail.partNo ?? detail.part_no) ?? "";
    const affectedQty =
      getString(detail.orderQuantity ?? detail.order_quantity ?? detail.quantity ?? detail.qty) ?? "";
    const purchaseOrderNo = supplierOrderNo(order);
    const deliveryDate = supplierOrderDeliveryDate(order);
    const affectedResource = [order.supplierName, materialName || materialNo].filter(Boolean).join(" / ");
    const timelineAnchorSeq = supplierOrderTimelineAnchorSeq(order);
    return {
      sourceType: "supplier_order",
      timelineAnchorKind: "supplier-order",
      timelineAnchorId: order.id,
      ...(timelineAnchorSeq !== null ? { timelineAnchorSeq } : {}),
      orderSupplierId: order.id,
      purchaseOrderId: order.purchaseOrderId ?? order.order?.id ?? "",
      purchaseOrderNo,
      relatedDocNo: purchaseOrderNo,
      requestNo: getString(order.payload.requestNo ?? order.order?.requestNo ?? orderPayload.requestNo) ?? "",
      projectNo: getString(detail.projectNo ?? detail.project_no ?? orderPayload.projectNo) ?? "",
      moldNo: getString(detail.moldNo ?? detail.mold_no ?? orderPayload.moldNo) ?? "",
      partNo: materialNo,
      affectedResource,
      affectedQty,
      unit: getString(detail.unit) ?? "件",
      estHours: "",
      ownerDept: "采购",
      type: "purchase_delay",
      level: "normal",
      supplierCode: order.supplierCode,
      supplierName: order.supplierName,
      deliveryDate,
      requestedDeliveryDate: deliveryDate,
      occurredAt: currentLocalDateTimeMinute(),
      expectedRecoveryAt: deliveryDate,
      description: `供应商「${order.supplierName}」反馈采购单 ${purchaseOrderNo} 存在交付异常，请采购协同处理。`,
    };
  }

  async function loadExceptionReportOptions(query: Record<string, unknown>) {
    const moldNo = getString(query.moldNo);
    const [workOrderResult, schedulingOrderResult, moldResult, equipmentResult] = await Promise.allSettled([
      listManagementWorkOrders({ pageSize: 80, moldNo: moldNo ?? undefined }),
      listEmbeddedSchedulingOrders(),
      listManagementMolds({ pageSize: 80, moldNo: moldNo ?? undefined }),
      listManagementEquipment({ pageSize: 80 }),
    ]);
    const workOrders = workOrderResult.status === "fulfilled" ? workOrderResult.value : [];
    const schedulingOrders = schedulingOrderResult.status === "fulfilled" ? schedulingOrderResult.value : [];
    const molds = moldResult.status === "fulfilled" ? moldResult.value : [];
    const equipments = equipmentResult.status === "fulfilled" ? equipmentResult.value : [];
    const normalizedMoldNo = moldNo?.trim().toUpperCase();
    const targetMold = normalizedMoldNo
      ? molds.find((row) => row.moldNo.trim().toUpperCase() === normalizedMoldNo)
      : undefined;
    const partResult = await listManagementParts({
      pageSize: 80,
      moldId: targetMold?.id ?? null,
      moldNo: moldNo ?? undefined,
    }).catch(() => []);
    return {
      workOrders,
      schedulingOrders,
      molds,
      parts: partResult,
      equipments,
    };
  }

  async function openExceptionReportCard(content: string) {
    appendLocalMessage("user", content);
    const query = buildExceptionReportQuery(content, schedulingContext);
    const { workOrders, schedulingOrders, molds, parts, equipments } = await loadExceptionReportOptions(query);
    const normalizedWorkId = getString(query.workId)?.trim().toUpperCase();
    const selectedWorkOrder = normalizedWorkId
      ? workOrders.find((row) => row.orderNo.trim().toUpperCase() === normalizedWorkId)
      : undefined;
    const partWorkOrders = selectedWorkOrder ? [selectedWorkOrder] : workOrders;
    const values = {
      ...query,
      workId: getString(query.workId) ?? selectedWorkOrder?.orderNo ?? "",
      moldNo: getString(query.moldNo) ?? selectedWorkOrder?.moldNo ?? "",
      partNo: getString(query.partNo) ?? selectedWorkOrder?.partNo ?? "",
      faultStartTime: currentLocalDateTimeMinute(),
      faultEndTime: "",
    };
    const workOrderOptions = [
      ...workOrderInteractionOptions(workOrders),
      ...schedulingOrderInteractionOptions(schedulingOrders),
    ];
    const moldOptions = moldInteractionOptions(molds);
    const partOptions = partInteractionOptions(partWorkOrders, parts);
    const interaction: InteractionRequest = {
      id: `management-exception-report-open-${Date.now()}`,
      type: "form",
      actionType: "management.exception_report.submit",
      title: "确认异常上报",
      message: "已根据你的描述整理异常信息。可以在卡片里修改，确认无误后直接提交到异常上报。",
      riskLevel: "medium",
      submitLabel: "提交异常上报",
      schema: [
        { name: "type", label: "异常类型", type: "select", required: true, options: exceptionTypeOptions() },
        { name: "level", label: "严重程度", type: "select", required: true, options: exceptionLevelOptions() },
        {
          name: "workId",
          label: "工单号",
          type: "select",
          options: selectInteractionOptions(workOrderOptions, values.workId, "请选择工单"),
          linkedValues: workOrderLinkedValues(workOrders),
        },
        {
          name: "moldNo",
          label: "模具号",
          type: "select",
          dependsOn: "workId",
          options: selectInteractionOptions(moldOptions, values.moldNo, "请选择模具"),
          optionGroups: moldOptionGroupsByWorkOrder(workOrders, moldOptions, values.moldNo),
        },
        {
          name: "partNo",
          label: "零件号",
          type: "select",
          dependsOn: "workId",
          options: selectInteractionOptions(partOptions, values.partNo, "请选择零件"),
          optionGroups: partOptionGroupsByWorkOrder(workOrders, partOptions, values.partNo),
        },
        {
          name: "affectedResource",
          label: "影响资源",
          type: "select",
          options: selectInteractionOptions(equipmentInteractionOptions(equipments), values.affectedResource, "请选择资源"),
        },
        { name: "faultStartTime", label: "故障开始", type: "datetime-split" },
        { name: "faultEndTime", label: "故障结束", type: "datetime-split" },
        { name: "description", label: "异常描述", type: "textarea", required: true },
      ],
      values,
    };
    appendLocalAssistantMessage(
      "可以，我已按你的描述预填异常上报表单。你可以直接修改字段，确认后提交即可。",
      "异常上报",
      undefined,
      interaction,
    );
  }

  async function loadOutsourceExceptionReportOptions(query: Record<string, unknown>) {
    const projectNo = getString(query.projectNo);
    const orderNo = getString(query.relatedDocNo);
    const [projectResult, orderResult] = await Promise.allSettled([
      listEntrustProjects({ pageSize: 80, projectNo: projectNo ?? undefined }),
      listEntrustOrders({
        pageSize: 80,
        projectNo: projectNo ?? undefined,
        orderNo: orderNo ?? undefined,
      }),
    ]);
    const projects = projectResult.status === "fulfilled" ? projectResult.value : [];
    const orders = orderResult.status === "fulfilled" ? orderResult.value : [];
    const normalizedOrderNo = orderNo?.trim().toUpperCase();
    const selectedOrder = normalizedOrderNo
      ? orders.find((row) => row.orderNo.trim().toUpperCase() === normalizedOrderNo)
      : undefined;

    const projectPartsMap: Record<string, EntrustScopeItem[]> = {};
    const partTargets = projects.filter((project) => project.id);
    const partResults = await Promise.allSettled(
      partTargets.map(async (project) => {
        const parts = await listEntrustProjectParts(project.id!);
        return {
          projectNo: project.projectNo,
          items: parts.map((part) => ({
            moldNo: part.moldNo,
            partNo: part.partNo,
            partName: part.partName,
          })),
        };
      }),
    );
    partResults.forEach((result) => {
      if (result.status === "fulfilled" && result.value.items.length) {
        projectPartsMap[result.value.projectNo] = result.value.items;
      }
    });

    const scopesByProject = buildEntrustProjectScopeMap(projects, orders, projectPartsMap);
    return { projects, orders, selectedOrder, scopesByProject, projectPartsMap };
  }

  async function openOutsourceExceptionReportCard(content: string) {
    appendLocalMessage("user", content);
    try {
      const query = buildOutsourceExceptionReportQuery(content, outsourceContext);
      const { projects, orders, scopesByProject } = await loadOutsourceExceptionReportOptions(query);
      const values = applyEntrustScopeDefaults(
        {
          ...query,
          projectNo: getString(query.projectNo) ?? "",
          relatedDocNo: getString(query.relatedDocNo) ?? "",
          moldNo: getString(query.moldNo) ?? "",
          partNo:
            getString(query.partNo) &&
            getString(query.partNo)?.toUpperCase() !== getString(query.projectNo)?.toUpperCase()
              ? getString(query.partNo)
              : "",
          affectedQty: getString(query.affectedQty) ?? "",
          unit: getString(query.unit) ?? "件",
          estHours: getString(query.estHours) ?? "",
          affectedResource: getString(query.affectedResource) ?? "",
          ownerDept: getString(query.ownerDept) ?? "委外",
        },
        orders,
        scopesByProject,
      );
      const projectKey = normalizeEntrustProjectKey(getString(values.projectNo));
      const activeScope = projectKey ? scopesByProject[projectKey] ?? [] : [];
      const projectOptions = entrustProjectInteractionOptions(projects);
      const orderOptions = entrustOrderInteractionOptions(orders);
      const moldLinkedValues = {
        ...entrustMoldLinkedValues(scopesByProject, projects),
      };
      const interaction: InteractionRequest = {
        id: `management-outsource-exception-report-open-${Date.now()}`,
        type: "form",
        actionType: "management.exception_report.submit",
        title: "确认委外异常上报",
        message:
          "已根据你的描述整理委外异常信息。可以在卡片里修改，确认无误后直接提交到委外异常管理。",
        riskLevel: "medium",
        submitLabel: "提交异常上报",
        schema: [
          {
            name: "type",
            label: "异常类型",
            type: "select",
            required: true,
            options: outsourceExceptionTypeOptions(),
          },
          {
            name: "level",
            label: "严重程度",
            type: "select",
            required: true,
            options: exceptionLevelOptions(),
          },
          {
            name: "projectNo",
            label: "项目号",
            type: "select",
            options: selectInteractionOptions(projectOptions, values.projectNo, "请选择项目"),
            linkedValues: entrustProjectLinkedValues(projects, orders, scopesByProject),
          },
          {
            name: "relatedDocNo",
            label: "委外单号",
            type: "select",
            dependsOn: "projectNo",
            options: selectInteractionOptions(orderOptions, values.relatedDocNo, "请选择委外单"),
            optionGroups: entrustOrderOptionGroupsByProject(orders, values.relatedDocNo),
            linkedValues: entrustOrderLinkedValues(orders),
          },
          {
            name: "moldNo",
            label: "模具号",
            type: "select",
            dependsOnKeys: ["relatedDocNo", "projectNo"],
            options: selectInteractionOptions(
              entrustScopeMoldOptionsFromItems(activeScope),
              values.moldNo,
              "请选择模具",
            ),
            optionGroups: entrustMoldOptionGroups(orders, scopesByProject, projects, values.moldNo),
            linkedValues: moldLinkedValues,
          },
          {
            name: "partNo",
            label: "零件号",
            type: "select",
            dependsOnKeys: ["relatedDocNo", "projectNo"],
            options: selectInteractionOptions(
              entrustScopePartOptionsFromItems(activeScope, getString(values.moldNo)),
              values.partNo,
              "请选择零件",
            ),
            optionGroups: entrustPartOptionGroups(
              orders,
              scopesByProject,
              projects,
              values.partNo,
              getString(values.moldNo),
            ),
          },
          {
            name: "affectedQty",
            label: "影响数量",
            type: "text",
            placeholder: "0",
          },
          {
            name: "unit",
            label: "单位",
            type: "text",
            placeholder: "件",
          },
          {
            name: "affectedResource",
            label: "影响范围",
            type: "text",
            placeholder: "加工商、工序或质量影响范围",
          },
          {
            name: "handleType",
            label: "处理方式",
            type: "select",
            options: outsourceHandleTypeOptions(),
          },
          {
            name: "estHours",
            label: "预估工时",
            type: "text",
            placeholder: "0",
          },
          {
            name: "sourceModule",
            label: "来源模块",
            type: "select",
            options: outsourceSourceModuleOptions(),
          },
          { name: "description", label: "异常描述", type: "textarea", required: true },
        ],
        values,
      };
      appendLocalAssistantMessage(
        "可以，我已按你的描述预填委外异常上报表单。你可以直接修改字段，确认后提交即可。",
        "委外异常上报",
        undefined,
        interaction,
      );
    } catch (error: unknown) {
      appendLocalAssistantMessage(
        error instanceof Error
          ? `委外异常上报表单加载失败：${error.message}。请带上项目号（如 E26-0014）或模具号后重试，或到 ERP「委外管理 → 异常管理」手工上报。`
          : "委外异常上报表单加载失败。请带上项目号（如 E26-0014）或模具号后重试。",
        "委外异常上报",
      );
    }
  }

  async function openProcurementExceptionReportCard(content: string) {
    appendLocalMessage("user", content);
    try {
      const query = buildProcurementExceptionReportQuery(content, procurementContext);
      const orders =
        purchaseWorkbenchOrders.length > 0 ? purchaseWorkbenchOrders : await listProcurementPurchaseOrders().catch(() => []);
      const orderOptions = procurementOrderInteractionOptions(orders);
      const normalizedOrderNo = getString(query.purchaseOrderNo ?? query.relatedDocNo)?.trim().toUpperCase();
      const selectedOrder = normalizedOrderNo
        ? orders.find((row) =>
            [row.orderNo, row.externalOrderId, row.requestNo, row.id]
              .filter(Boolean)
              .some((value) => String(value).trim().toUpperCase() === normalizedOrderNo),
          )
        : undefined;
      const linkedValues = procurementOrderLinkedValues(orders);
      const selectedLinked = selectedOrder
        ? linkedValues[selectedOrder.orderNo || selectedOrder.externalOrderId || selectedOrder.requestNo || selectedOrder.id] ?? {}
        : {};
      const values = {
        ...query,
        ...selectedLinked,
        purchaseOrderNo: getString(query.purchaseOrderNo) ?? getString(selectedLinked.purchaseOrderNo) ?? "",
        relatedDocNo: getString(query.relatedDocNo) ?? getString(selectedLinked.relatedDocNo) ?? "",
        requestNo: getString(query.requestNo) ?? getString(selectedLinked.requestNo) ?? "",
        projectNo: getString(query.projectNo) ?? getString(selectedLinked.projectNo) ?? "",
        moldNo: getString(query.moldNo) ?? getString(selectedLinked.moldNo) ?? "",
        partNo: getString(query.partNo) ?? getString(selectedLinked.partNo) ?? "",
        affectedQty: getString(query.affectedQty) ?? "",
        unit: getString(query.unit) ?? "件",
        estHours: getString(query.estHours) ?? "",
        affectedResource: getString(query.affectedResource) ?? getString(selectedLinked.affectedResource) ?? "",
        ownerDept: getString(query.ownerDept) ?? "采购",
      };
      const interaction: InteractionRequest = {
        id: `management-procurement-exception-report-open-${Date.now()}`,
        type: "form",
        actionType: "management.exception_report.submit",
        title: "确认采购异常上报",
        message: "已根据你的描述整理采购异常信息。可以在卡片里修改，确认无误后直接提交到采购异常管理。",
        riskLevel: "medium",
        submitLabel: "提交异常上报",
        schema: [
          {
            name: "type",
            label: "异常类型",
            type: "select",
            required: true,
            options: procurementExceptionTypeOptions(),
          },
          {
            name: "level",
            label: "严重程度",
            type: "select",
            required: true,
            options: exceptionLevelOptions(),
          },
          {
            name: "purchaseOrderNo",
            label: "采购单号",
            type: "select",
            options: selectInteractionOptions(orderOptions, values.purchaseOrderNo, "请选择采购单"),
            linkedValues,
          },
          { name: "requestNo", label: "申请单号", type: "text" },
          { name: "projectNo", label: "项目号", type: "text" },
          { name: "moldNo", label: "模具号", type: "text" },
          { name: "partNo", label: "零件号", type: "text" },
          {
            name: "affectedResource",
            label: "影响范围",
            type: "text",
            placeholder: "供应商、物料或采购环节",
          },
          { name: "affectedQty", label: "影响数量", type: "text", placeholder: "0" },
          { name: "unit", label: "单位", type: "text", placeholder: "件" },
          { name: "estHours", label: "预估影响", type: "text", placeholder: "小时" },
          { name: "ownerDept", label: "责任部门", type: "text" },
          { name: "description", label: "异常描述", type: "textarea", required: true },
        ],
        values,
      };
      appendLocalAssistantMessage(
        "可以，我已按你的描述预填采购异常上报表单。你可以直接修改字段，确认后提交即可。",
        "采购异常上报",
        undefined,
        interaction,
      );
    } catch (error: unknown) {
      appendLocalAssistantMessage(
        error instanceof Error
          ? `采购异常上报表单加载失败：${error.message}。请补充采购单号或异常描述后重试。`
          : "采购异常上报表单加载失败。请补充采购单号或异常描述后重试。",
        "采购异常上报",
      );
    }
  }

  function openSupplierOrderExceptionReportCard(order: ProcurementOrderAssignment) {
    const values = supplierOrderDefaultExceptionValues(order);
    const interaction: InteractionRequest = {
      id: `supplier-order-exception-report-${order.id}-${Date.now()}`,
      type: "form",
      actionType: "procurement.supplier_exception.submit",
      title: "确认采购异常上报",
      message: "已根据当前供应商订单预填采购异常信息。可以在卡片里修改，确认无误后直接提交到采购异常管理。",
      riskLevel: "medium",
      submitLabel: "提交异常上报",
      schema: [
        {
          name: "type",
          label: "异常类型",
          type: "select",
          required: true,
          options: procurementExceptionTypeOptions(),
        },
        {
          name: "level",
          label: "严重程度",
          type: "select",
          required: true,
          options: exceptionLevelOptions(),
        },
        {
          name: "purchaseOrderNo",
          label: "采购单号",
          type: "select",
          options: singleSelectInteractionOptions(values.purchaseOrderNo, "请选择采购单"),
        },
        { name: "requestNo", label: "申请单号", type: "text" },
        { name: "projectNo", label: "项目号", type: "text" },
        { name: "moldNo", label: "模具号", type: "text" },
        { name: "partNo", label: "零件号/物料号", type: "text" },
        { name: "affectedResource", label: "影响范围", type: "text" },
        { name: "affectedQty", label: "影响数量", type: "text" },
        { name: "unit", label: "单位", type: "text" },
        { name: "estHours", label: "预计影响", type: "text", placeholder: "小时" },
        { name: "ownerDept", label: "责任部门", type: "text" },
        { name: "description", label: "异常描述", type: "textarea", required: true },
      ],
      values,
    };
    appendLocalAssistantMessage(
      "可以，我已按当前供应商订单预填采购异常上报表单。你可以直接修改字段，确认后提交即可。",
      "采购异常上报",
      undefined,
      interaction,
    );
  }

  function openSchedulingOutsourceModalCard(content: string) {
    appendLocalMessage("user", content);
    const scope = schedulingOutsourceScopeFromText(content);
    const order = extractSchedulingOrderFromText(content) ?? schedulingContext.order;
    const mold = extractMoldNoFromText(content) ?? schedulingContext.mold;
    const part = extractPartNoFromText(content, mold) ?? schedulingContext.part;
    const scopeTitle = scope === "operation" ? "工序委外" : scope === "part" ? "零件委外" : "批次委外";
    const scopeHint =
      scope === "operation"
        ? "将优先带入工序委外视图。"
        : scope === "part"
          ? "将优先带入零件委外视图。"
          : "可在弹窗里选择零件委外或工序委外。";
    const interaction: InteractionRequest = {
      id: `scheduling-outsource-batch-open-${Date.now()}`,
      type: "form",
      actionType: "scheduling.outsource_modal.open",
      title: `打开排产${scopeTitle}弹窗`,
      message: `将在当前页面打开排产工作台的${scopeTitle}弹窗。${scopeHint}`,
      riskLevel: "low",
      submitLabel: `打开${scopeTitle}弹窗`,
      values: {
        view: "outsource_batch",
        title: scopeTitle,
        ...(order ? { order } : {}),
        ...(mold ? { mold } : {}),
        ...(part ? { part } : {}),
        query: {
          ...schedulingContext,
          modal: "outsource-batch",
          ...(order ? { order } : {}),
          ...(mold ? { mold, mold_no: mold } : {}),
          ...(part ? { part, part_no: part } : {}),
          ...(scope ? { outsource_scope: scope } : {}),
          fromAgent: "1",
        },
      },
    };
    appendLocalAssistantMessage(
      `可以，点击下方按钮会打开排产工作台里的${scopeTitle}弹窗；具体选择和提交仍在弹窗内完成。`,
      "排产委外",
      undefined,
      interaction,
    );
  }

  function openSchedulingRouteAdjustmentModalCard(content: string) {
    appendLocalMessage("user", content);
    const order = extractSchedulingOrderFromText(content) ?? schedulingContext.order;
    const mold = extractMoldNoFromText(content) ?? schedulingContext.mold;
    const part = extractPartNoFromText(content, mold) ?? schedulingContext.part;
    const query = {
      ...schedulingContext,
      modal: "route-adjustment",
      ...(order ? { order, work_id: order } : {}),
      ...(mold ? { mold, mold_no: mold } : {}),
      ...(part ? { part, part_no: part } : {}),
      fromAgent: "1",
    };
    const interaction: InteractionRequest = {
      id: `scheduling-route-adjustment-open-${Date.now()}`,
      type: "form",
      actionType: "scheduling.route_adjustment_modal.open",
      title: "打开工艺路线调整弹窗",
      message: "将在当前页面打开排产工艺路线调整弹窗。请先选择需要修改工序的工单，再选择当前工序、目标工艺和调整原因。",
      riskLevel: "medium",
      submitLabel: "打开工艺路线调整",
      values: {
        view: "route_adjustment",
        title: "工艺路线调整",
        ...(order ? { order, workId: order, work_id: order } : {}),
        ...(mold ? { mold } : {}),
        ...(part ? { part } : {}),
        query,
      },
    };
    appendLocalAssistantMessage(
      "可以，点击下方按钮会打开工艺路线调整弹窗；先选工单，再选择要调整的工序和目标工艺。",
      "工艺路线调整",
      undefined,
      interaction,
    );
  }

  function openMoldWholeOutsourceConfirmation(moldNo: string) {
    const interaction: InteractionRequest = {
      id: `management-mold-outsource-${moldNo}-${Date.now()}`,
      type: "approval",
      actionType: "management.mold_outsource.confirm",
      title: "确认模具整套委外",
      message: [
        `确定要将模具号为 ${moldNo} 的整套模具发起委外吗？`,
        "确认后将按模具管理里的“模具委外”入口创建委外项目。",
        "未确认前不会创建委外项目。",
      ].join("\n"),
      riskLevel: "high",
      submitLabel: "确认发起委外",
      values: {
        moldNo,
        idempotencyKey: `management:mold-outsource:${moldNo}`,
      },
      options: [{ label: "确认发起委外", value: "confirm", description: "确认无误后提交" }],
    };
    appendLocalAssistantMessage(
      [`请确认是否发起整套模具委外。`, `模具号：${moldNo}`].join("\n"),
      "模具委外",
      undefined,
      interaction,
    );
  }

  function openMoldWholeOutsourceFromChat(content: string) {
    appendLocalMessage("user", content);
    const moldNo = extractMoldNoFromText(content);
    if (!moldNo) {
      setPendingMoldOutsourcePromptValue(true);
      appendLocalAssistantMessage(
        "要发起哪套模具的整套委外？请告诉我模具号，例如：M250238-P4。",
        "模具委外",
      );
      return;
    }
    setPendingMoldOutsourcePromptValue(false);
    openMoldWholeOutsourceConfirmation(moldNo);
  }

  function pickMoldOutsourceTarget(rows: ManagementMoldRow[], moldNo: string): ManagementMoldRow | null {
    const normalized = moldNo.trim().toUpperCase();
    return (
      rows.find((row) => row.moldNo.trim().toUpperCase() === normalized) ??
      rows.find((row) => row.moldNo.trim().toUpperCase().includes(normalized)) ??
      rows[0] ??
      null
    );
  }

  async function executeMoldWholeOutsource(values: Record<string, unknown>, interactionKey: string) {
    const moldNo = getString(values.moldNo);
    if (!moldNo) {
      appendLocalAssistantMessage("缺少模具号，未发起模具委外。", "模具委外");
      return;
    }
    setWorkflowSubmitting(true);
    try {
      const rows = await listManagementMolds({ moldNo });
      const target = pickMoldOutsourceTarget(rows, moldNo);
      if (!target) {
        appendLocalAssistantMessage(`没有在模具管理里找到模具 ${moldNo}，请核对模具号后再试。`, "模具委外");
        return;
      }
      const result = await launchManagementMoldOutsource(target.id);
      const data = getRecord(result.data) ?? result;
      const created = data.created !== false;
      const projectNo = getString(data.projectNo ?? data.project_no ?? data.projectCode ?? data.project_code);
      const projectId = getString(data.projectId ?? data.project_id ?? data.id);
      const widget: MessageWidget = {
        id: `management-mold-outsource-result-${Date.now()}`,
        type: "management.mold_outsource.result",
        title: "模具整套委外结果",
        subtitle: "已调用模具管理操作列的模具委外入口",
        badges: [created ? "已发起" : "已存在", "模具委外"],
        stats: [
          { label: "模具号", value: target.moldNo },
          { label: "模具名称", value: target.moldName || "-" },
          { label: "处理结果", value: created ? "已发起模具委外" : "已存在模具委外项目" },
          ...(projectNo ? [{ label: "项目号", value: projectNo }] : []),
          ...(projectId ? [{ label: "项目ID", value: projectId }] : []),
        ],
      };
      appendLocalAssistantMessage(
        created
          ? `已按模具 ${target.moldNo} 发起整套模具委外。`
          : `模具 ${target.moldNo} 已存在委外项目，未重复创建。`,
        "模具委外",
        [widget],
      );
      setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
      touchSession(sessionId);
    } catch (error) {
      appendLocalAssistantMessage(error instanceof Error ? error.message : "发起模具委外失败。", "模具委外");
    } finally {
      setWorkflowSubmitting(false);
    }
  }

  function exceptionSourceType(type: string) {
    if (type === "scrap" || type === "rework") {
      return "scrap_rework";
    }
    return "production";
  }

  function exceptionNumberValue(value: unknown) {
    const text = getString(value);
    if (!text) {
      return undefined;
    }
    const number = Number(text);
    return Number.isFinite(number) ? number : undefined;
  }

  function exceptionDateTimeValue(value: unknown) {
    const text = getString(value);
    if (!text) {
      return undefined;
    }
    const normalized = text.trim();
    const match = normalized.match(/^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(?::(\d{2}))?$/);
    if (match) {
      return `${match[1]} ${match[2]}:${match[3] ?? "00"}`;
    }
    if (/^\d{4}-\d{2}-\d{2}T?$/.test(normalized)) {
      return undefined;
    }
    return normalized;
  }

  function buildProductionExceptionPayload(values: Record<string, unknown>) {
    const legacyQuery = getRecord(values.query) ?? {};
    const merged = { ...legacyQuery, ...values };
    let type = getString(merged.type) ?? "other_issue";
    const description = getString(merged.description);
    const workId = getString(merged.workId ?? merged.work_id ?? merged.relatedDocNo ?? merged.related_doc_no);
    const moldNo = getString(merged.moldNo ?? merged.mold_no);
    const partNo = getString(merged.partNo ?? merged.part_no ?? merged.partId ?? merged.part_id);
    const affectedResource = getString(merged.affectedResource ?? merged.affected_resource ?? merged.resource);
    const faultStartTime = exceptionDateTimeValue(merged.faultStartTime ?? merged.fault_start_time);
    const faultEndTime = exceptionDateTimeValue(merged.faultEndTime ?? merged.fault_end_time);
    const faultRemark = getString(merged.faultRemark ?? merged.fault_remark);
    if (type === "machine_fault" && (!affectedResource || !faultStartTime || !faultEndTime)) {
      type = "other_issue";
    }
    const payload: Record<string, unknown> = {
      sourceType: exceptionSourceType(type),
      sourceModule: getString(merged.sourceModule ?? merged.source_module) ?? "排产执行",
      type,
      level: getString(merged.level) ?? "normal",
      handleType: "manual_followup",
      relatedDocType: workId ? "work_order" : "manual_record",
      relatedDocNo: workId,
      workId,
      moldNo,
      partNo,
      partId: partNo,
      objectType: partNo ? "part" : undefined,
      objectNo: partNo,
      affectedResource,
      description,
      ownerDept: getString(merged.ownerDept ?? merged.owner_dept) ?? "生产",
      unit: getString(merged.unit) ?? "件",
      affectedQty: exceptionNumberValue(merged.affectedQty ?? merged.affected_qty),
      estHours: exceptionNumberValue(merged.estHours ?? merged.est_hours),
      needRepair: /返修|整修/.test(description ?? "") ? 1 : 0,
      needRemold: /修模|改模/.test(description ?? "") ? 1 : 0,
      needPlan: 0,
    };
    if (type === "machine_fault" && affectedResource && faultStartTime && faultEndTime) {
      payload.machineFaultDetail = {
        resourceId: affectedResource,
        faultStartTime,
        faultEndTime,
        remark: faultRemark ?? description,
      };
    }
    Object.keys(payload).forEach((key) => {
      if (payload[key] === undefined || payload[key] === null || payload[key] === "") {
        delete payload[key];
      }
    });
    return { payload, type, description, affectedResource, faultStartTime, faultEndTime, workId, moldNo, partNo };
  }

  function buildOutsourceExceptionPayload(values: Record<string, unknown>) {
    const merged = { ...values };
    const type = getString(merged.type) ?? "other_issue";
    const description = getString(merged.description);
    const projectNo = getString(merged.projectNo);
    const relatedDocNo = getString(merged.relatedDocNo);
    const moldNo = getString(merged.moldNo);
    const partNo = getString(merged.partNo);
    const payload: Record<string, unknown> = {
      sourceType: "outsourcing",
      sourceModule: getString(merged.sourceModule) ?? "委外订单",
      type,
      level: getString(merged.level) ?? "normal",
      handleType: getString(merged.handleType) ?? "manual_followup",
      projectNo,
      moldNo,
      relatedDocType: getString(merged.relatedDocType) ?? "outsourcing_order",
      relatedDocNo,
      partId: partNo,
      partNo,
      objectType: partNo ? "part" : undefined,
      objectNo: partNo ?? moldNo ?? relatedDocNo ?? projectNo,
      affectedQty: exceptionNumberValue(merged.affectedQty),
      unit: getString(merged.unit) ?? "件",
      affectedResource: getString(merged.affectedResource),
      ownerDept: getString(merged.ownerDept) ?? "委外",
      ownerUser: getString(merged.ownerUser),
      description,
      estHours: exceptionNumberValue(merged.estHours),
      needRepair: 0,
      needRemold: 0,
      needPlan: 0,
    };
    Object.keys(payload).forEach((key) => {
      if (payload[key] === undefined || payload[key] === null || payload[key] === "") {
        delete payload[key];
      }
    });
    return { payload, type, description, projectNo, relatedDocNo, moldNo, partNo };
  }

  function buildProcurementExceptionPayload(values: Record<string, unknown>) {
    const merged = { ...values };
    const type = getString(merged.type) ?? "purchase_issue";
    const description = getString(merged.description);
    const purchaseOrderNo = getString(merged.purchaseOrderNo ?? merged.purchase_order_no ?? merged.relatedDocNo);
    const relatedDocNo = getString(merged.relatedDocNo) ?? purchaseOrderNo;
    const requestNo = getString(merged.requestNo ?? merged.request_no);
    const projectNo = getString(merged.projectNo);
    const moldNo = getString(merged.moldNo);
    const partNo = getString(merged.partNo);
    const payload: Record<string, unknown> = {
      sourceType: "purchase",
      sourceModule: getString(merged.sourceModule) ?? "采购执行",
      type,
      level: getString(merged.level) ?? "normal",
      handleType: getString(merged.handleType) ?? "manual_followup",
      relatedDocType: getString(merged.relatedDocType) ?? (relatedDocNo ? "purchase_order" : "manual_record"),
      relatedDocNo,
      projectNo,
      moldNo,
      partId: partNo,
      partNo,
      objectType: partNo ? "part" : undefined,
      objectNo: partNo ?? moldNo ?? relatedDocNo ?? requestNo,
      affectedQty: exceptionNumberValue(merged.affectedQty),
      unit: getString(merged.unit) ?? "件",
      affectedResource: getString(merged.affectedResource),
      ownerDept: getString(merged.ownerDept) ?? "采购",
      ownerUser: getString(merged.ownerUser),
      description,
      estHours: exceptionNumberValue(merged.estHours),
      needRepair: 0,
      needRemold: 0,
      needPlan: 0,
    };
    Object.keys(payload).forEach((key) => {
      if (payload[key] === undefined || payload[key] === null || payload[key] === "") {
        delete payload[key];
      }
    });
    return { payload, type, description, projectNo, relatedDocNo, requestNo, moldNo, partNo };
  }

  async function executeProductionExceptionReport(values: Record<string, unknown>, interactionKey: string) {
    const sourceType = getString(values.sourceType);
    const isOutsourceReport = sourceType === "outsourcing";
    const isProcurementReport = sourceType === "purchase";
    const built = isOutsourceReport
      ? buildOutsourceExceptionPayload(values)
      : isProcurementReport
        ? buildProcurementExceptionPayload(values)
        : buildProductionExceptionPayload(values);
    const { payload, type, description } = built;
    const workId = "workId" in built ? built.workId : undefined;
    const moldNo = built.moldNo;
    const partNo = built.partNo;
    const projectNo = "projectNo" in built ? built.projectNo : undefined;
    const relatedDocNo = "relatedDocNo" in built ? built.relatedDocNo : undefined;
    const requestNo = "requestNo" in built ? built.requestNo : undefined;
    const affectedResource = "affectedResource" in built ? built.affectedResource : undefined;
    const faultStartTime = "faultStartTime" in built ? built.faultStartTime : undefined;
    const faultEndTime = "faultEndTime" in built ? built.faultEndTime : undefined;
    if (!type || !description) {
      appendLocalAssistantMessage("异常类型和异常描述不能为空，请补充后再提交。", "异常上报");
      return;
    }
    if (type === "machine_fault" && (!affectedResource || !faultStartTime || !faultEndTime)) {
      appendLocalAssistantMessage(
        "机台故障需要填写影响资源、故障开始和故障结束时间。请在卡片里补充后再提交，时间格式建议使用 YYYY-MM-DD HH:mm:ss。",
        "异常上报",
      );
      return;
    }
    setWorkflowSubmitting(true);
    setSubmittingInteractionKey(interactionKey);
    try {
      const result = await submitManagementProductionException(payload);
      const data = getRecord(result.data) ?? result;
      const exceptionId = getString(data.id ?? data.exceptionId ?? data.exception_id ?? data.displayNo ?? data.display_no);
      const widget: MessageWidget = {
        id: `management-exception-report-result-${Date.now()}`,
        type: "management.exception_report.result",
        title: isOutsourceReport ? "委外异常上报结果" : isProcurementReport ? "采购异常上报结果" : "异常上报结果",
        subtitle: isOutsourceReport
          ? "已提交到 management-system 委外异常管理"
          : isProcurementReport
            ? "已提交到 management-system 采购异常管理"
          : "已提交到 management-system 异常上报",
        badges: ["已提交", isOutsourceReport ? "委外异常" : isProcurementReport ? "采购异常" : "异常上报"],
        stats: [
          {
            label: "异常类型",
            value: exceptionOptionLabel(
              isOutsourceReport
                ? outsourceExceptionTypeOptions()
                : isProcurementReport
                  ? procurementExceptionTypeOptions()
                  : exceptionTypeOptions(),
              payload.type,
            ),
          },
          { label: "严重程度", value: exceptionOptionLabel(exceptionLevelOptions(), payload.level) },
          ...(isOutsourceReport || isProcurementReport
            ? [
                { label: isProcurementReport ? "采购单号" : "项目号", value: isProcurementReport ? relatedDocNo || "-" : projectNo || "-" },
                { label: isProcurementReport ? "申请单号" : "委外单号", value: isProcurementReport ? requestNo || "-" : relatedDocNo || "-" },
              ]
            : [{ label: "工单号", value: workId || "-" }]),
          { label: "模具/零件", value: [moldNo, partNo].filter(Boolean).join(" / ") || "-" },
          ...(exceptionId ? [{ label: "异常编号", value: exceptionId }] : []),
        ],
      };
      appendLocalAssistantMessage(
        isOutsourceReport ? "委外异常已上报成功。" : isProcurementReport ? "采购异常已上报成功。" : "异常已上报成功。",
        isOutsourceReport ? "委外异常上报" : isProcurementReport ? "采购异常上报" : "异常上报",
        [widget],
      );
      setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
      touchSession(sessionId);
    } catch (error) {
      appendLocalAssistantMessage(error instanceof Error ? error.message : "异常上报失败。", "异常上报");
    } finally {
      setSubmittingInteractionKey(null);
      setWorkflowSubmitting(false);
    }
  }

  async function executeSupplierOrderExceptionReport(values: Record<string, unknown>, interactionKey: string) {
    const orderSupplierId = getString(values.orderSupplierId);
    const description = getString(values.description ?? values.reason);
    const type = getString(values.type) ?? "purchase_delay";
    if (!orderSupplierId) {
      appendLocalAssistantMessage("缺少供应商订单绑定，无法提交这条异常。请从供应商订单卡片重新发起。", "采购异常上报");
      return;
    }
    if (!description) {
      appendLocalAssistantMessage("异常描述不能为空，请补充后再提交。", "采购异常上报");
      return;
    }
    setWorkflowSubmitting(true);
    setSubmittingInteractionKey(interactionKey);
    try {
      const payload = {
        exceptionType: type,
        type,
        level: getString(values.level) ?? "normal",
        severity: getString(values.level) ?? "normal",
        partName: getString(values.partNo),
        affectedMaterial: getString(values.affectedResource ?? values.partNo),
        affectedMaterialNo: getString(values.partNo),
        affectedQty: getString(values.affectedQty),
        unit: getString(values.unit) ?? "件",
        reason: description,
        remark: description,
        requestedDeliveryDate: getString(values.expectedRecoveryAt ?? values.requestedDeliveryDate ?? values.deliveryDate),
        deliveryDate: getString(values.deliveryDate),
        occurredAt: getString(values.occurredAt),
        expectedRecoveryAt: getString(values.expectedRecoveryAt),
        orderNo: getString(values.purchaseOrderNo ?? values.relatedDocNo),
        requestNo: getString(values.requestNo),
        supplierCode: getString(values.supplierCode),
        supplierName: getString(values.supplierName),
        projectNo: getString(values.projectNo),
        moldNo: getString(values.moldNo),
        ownerDept: getString(values.ownerDept) ?? "采购",
        sourceType: "supplier_order",
        purchaseOrderId: getString(values.purchaseOrderId),
      };
      const result = await reportSupplierOrderException(orderSupplierId, payload);
      const exceptionId = getString(result.id ?? result.exceptionId ?? getRecord(result.payload)?.exceptionId);
      const widget: MessageWidget = {
        id: `supplier-order-exception-result-${Date.now()}`,
        type: "management.exception_report.result",
        title: "采购异常上报结果",
        subtitle: "已提交供应商订单异常，并进入 ERP 采购跟单异常回传队列",
        badges: ["已提交", "采购异常", "供应商跟单"],
        stats: [
          { label: "异常类型", value: exceptionOptionLabel(procurementExceptionTypeOptions(), type) },
          { label: "严重程度", value: exceptionOptionLabel(exceptionLevelOptions(), payload.level) },
          { label: "采购单号", value: payload.orderNo || "-" },
          { label: "供应商", value: payload.supplierName || "-" },
          ...(exceptionId ? [{ label: "异常编号", value: exceptionId }] : []),
        ],
      };
      appendLocalAssistantMessage("采购异常已提交，已同步到供应商订单异常并等待 ERP 回传处理。", "采购异常上报", [widget]);
      setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
      touchSession(sessionId);
    } catch (error) {
      appendLocalAssistantMessage(error instanceof Error ? error.message : "采购异常上报失败。", "采购异常上报");
    } finally {
      setSubmittingInteractionKey(null);
      setWorkflowSubmitting(false);
    }
  }

  function openSchedulingWriteConfirmationCard(
    actionType: "scheduling.formal_schedule.confirm" | "scheduling.batch_schedule.confirm" | "scheduling.outsource.confirm",
    values: Record<string, unknown>,
  ) {
    const idempotencyKey = schedulingIdempotencyKey(actionType, values);
    const order = getString(values.order) ?? getString(values.orderNo) ?? getString(values.order_no);
    const part = getString(values.part) ?? getString(values.partNo) ?? getString(values.part_no);
    const orders = Array.isArray(values.orders) ? values.orders.filter((item) => item) : [];
    const batchScope = getString(values.batchScope);
    const selectedOutsource = getRecord(values.selectedOutsource);
    const target = getString(values.target) ?? getString(selectedOutsource?.target);
    const supplier =
      getString(values.supplier) ??
      getString(values.supplierName) ??
      getString(values.supplierId) ??
      getString(values.supplier_id);
    const scopeItems = [
      actionType === "scheduling.batch_schedule.confirm" && orders.length > 0 ? `工单 ${orders.length} 张` : null,
      actionType === "scheduling.batch_schedule.confirm" && orders.length === 0 && batchScope === "pending_orders"
        ? "当前待排产工单"
        : null,
      order ? `工单 ${order}` : null,
      part ? `零件 ${part}` : null,
      target ? `委外目标 ${target}` : null,
      actionType === "scheduling.outsource.confirm" && supplier ? `供应商 ${supplier}` : null,
    ].filter(Boolean);
    const title =
      actionType === "scheduling.outsource.confirm"
        ? "确认委外处理"
        : actionType === "scheduling.batch_schedule.confirm"
          ? "确认批量正式排产"
          : "确认正式排产";
    const submitLabel =
      actionType === "scheduling.outsource.confirm"
        ? "确认委外处理"
        : actionType === "scheduling.batch_schedule.confirm"
          ? "确认批量正式排产"
          : "确认正式排产";
    const actionHint =
      actionType === "scheduling.outsource.confirm"
        ? "确认后会提交委外处理。"
        : actionType === "scheduling.batch_schedule.confirm"
          ? "确认后会把选中的工单提交到正式排产。"
          : "确认后会把该工单提交到正式排产。";
    const interaction: InteractionRequest = {
      id: `${actionType}-${Date.now()}`,
      type: "approval",
      actionType,
      title,
      message: [
        actionHint,
        "未确认前不会写入排产结果。",
        scopeItems.length ? `请核对：${scopeItems.join(" / ")}。` : "请核对下方排产信息。",
      ].join("\n"),
      riskLevel: "high",
      submitLabel,
      values: {
        ...values,
        actionType,
        idempotencyKey,
        confirmationSource: "frontend_interaction_card",
      },
      options: [{ label: submitLabel, value: "confirm", description: "确认无误后提交" }],
    };
    appendLocalAssistantMessage(
      [
        "请核对下方排产信息。",
        "确认无误后点击按钮；如果信息不对，可以直接忽略这张卡片。",
      ].join("\n"),
      "排产确认",
      undefined,
      interaction,
    );
  }

  function maybeOpenSchedulingSelectionConfirmation(submission: InteractionSubmission, values: Record<string, unknown>) {
    const selectedValue = String(values.selectedValue ?? submission.value ?? "").trim();
    if (selectedValue === "formal_schedule") {
      openSchedulingWriteConfirmationCard("scheduling.formal_schedule.confirm", {
        ...values,
        selectedValue,
        action: values.action ?? "run",
      });
      return true;
    }
    if (selectedValue === "batch_schedule") {
      openSchedulingWriteConfirmationCard("scheduling.batch_schedule.confirm", {
        ...values,
        selectedValue,
        action: values.action ?? "run",
      });
      return true;
    }
    return false;
  }

  function handleEmbeddedOutsourceChoice(values: Record<string, unknown>, interactionKey: string) {
    const outsourceRows = getRecordArray(values.outsourceRows);
    const supplierCandidates = getRecordArray(values.supplierCandidates);
    const decision = String(values.decision ?? "accept");
    const selectedKey = String(values.outsourceKey ?? "");
    const selectedOutsourceKeys = Array.isArray(values.selectedOutsourceKeys)
      ? (values.selectedOutsourceKeys as unknown[])
      : null;
    const selectedKeys = selectedOutsourceKeys
      ? selectedOutsourceKeys.map((item: unknown) => String(item)).filter(Boolean)
      : selectedKey
        ? [selectedKey]
        : [];
    const supplierId = String(values.supplierId ?? "");
    const selectedRows = outsourceRows.filter((row) => selectedKeys.includes(String(row.key ?? row.target ?? "")));
    const effectiveSelectedRows = selectedRows.length ? selectedRows : selectedOutsourceKeys ? [] : outsourceRows.slice(0, 1);
    const selectedRow = effectiveSelectedRows[0] ?? {};
    const selectedSupplier = supplierCandidates.find((supplier) => String(supplier.id ?? "") === supplierId);
    const decisionText =
      decision === "ignore" ? "暂不委外" : decision === "review" ? "待人工复核" : "接受委外建议";
    const supplierName = selectedSupplier
      ? `${String(selectedSupplier.name ?? "-")}${
          selectedSupplier.code ? `（${String(selectedSupplier.code)}）` : ""
        }`
      : "暂不指定";
    const reason = String(values.reason ?? "").trim() || "-";
    const widget: MessageWidget = {
      id: `embedded-outsource-choice-result-${Date.now()}`,
      type: "scheduling.outsource.selection.preview",
      title: "委外人工选择预览",
      subtitle: "阶段4先记录选择，确认前不执行 machine-schedule/outsource 写入",
      badges: ["委外建议", "未落库"],
      stats: [
        { label: "处理方式", value: decisionText },
        { label: "已选委外", value: effectiveSelectedRows.length },
        { label: "候选供应商", value: supplierName },
        { label: "写入状态", value: "未写入排产系统" },
      ],
      sections: [
        {
          title: "选择明细",
          columns: [
            { key: "target", label: "目标" },
            { key: "resource", label: "设备/资源" },
            { key: "windowStart", label: "开始时间" },
            { key: "windowEnd", label: "结束时间" },
            { key: "reason", label: "建议原因" },
            { key: "choiceReason", label: "人工原因" },
          ],
          rows: effectiveSelectedRows.map((row) => ({
            target: row.target ?? "-",
            resource: row.resource ?? "-",
            windowStart: formatPreplanFullMinute(getString(row.windowStart) ?? getString(row.start)),
            windowEnd: formatPreplanFullMinute(getString(row.windowEnd) ?? getString(row.end)),
            window: row.window ?? "-",
            reason: row.reason ?? "-",
            choiceReason: reason,
          })),
          total: effectiveSelectedRows.length,
          unit: "条",
        },
      ],
    };
    appendLocalAssistantMessage(
      [
        "已记录本次委外人工选择预览。",
        `处理方式：${decisionText}`,
        `委外目标：已选 ${effectiveSelectedRows.length} 条`,
        `候选供应商：${supplierName}`,
        `原因：${reason}`,
        decision === "accept"
          ? "注意：下一步会打开委外确认卡，确认前不会写入排产系统。"
          : "注意：本次未写入排产系统。",
      ].join("\n"),
      "委外选择预览",
      [widget],
    );
    setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
    if (decision === "accept" && effectiveSelectedRows.length > 0) {
      openSchedulingWriteConfirmationCard("scheduling.outsource.confirm", {
        ...values,
        action: "outsource_operation",
        target: selectedRow.target ?? null,
        resource: selectedRow.resource ?? null,
        window: selectedRow.window ?? null,
        selectedOutsource: selectedRow,
        selectedOutsourceRows: effectiveSelectedRows,
        selectedSupplier: selectedSupplier ?? null,
        supplierId: supplierId || null,
        supplierName: selectedSupplier?.name ?? null,
        reason,
      });
    }
    touchSession(sessionId);
  }

  function uniqueNonEmptyStrings(items: unknown[]) {
    const result: string[] = [];
    const seen = new Set<string>();
    for (const item of items) {
      const text = getString(item);
      if (!text || text === "-") {
        continue;
      }
      if (!seen.has(text)) {
        seen.add(text);
        result.push(text);
      }
    }
    return result;
  }

  function schedulingPartWithMold(mold: string | null | undefined, part: string | null | undefined) {
    const normalizedPart = part?.trim();
    const normalizedMold = mold?.trim();
    if (!normalizedPart) {
      return null;
    }
    if (normalizedMold && !normalizedPart.startsWith(`${normalizedMold}-`)) {
      return `${normalizedMold}-${normalizedPart}`;
    }
    return normalizedPart;
  }

  function openFormalScheduleFromEmbeddedPreplan(values: Record<string, unknown>) {
    const preplanRows = getRecordArray(values.preplanRows);
    const timelineRows = getRecordArray(getRecord(values.timelineSection)?.rows);
    const operationRows = getRecordArray(getRecord(values.operationSection)?.rows);
    const rows = preplanRows.length ? preplanRows : timelineRows.length ? timelineRows : operationRows;
    const explicitOrder = getString(values.order);
    const requestedOrders = uniqueNonEmptyStrings(Array.isArray(values.requestedOrders) ? values.requestedOrders : []);
    const rowOrders = uniqueNonEmptyStrings(rows.map((row) => row.order));
    const orders = uniqueNonEmptyStrings([
      explicitOrder,
      ...(requestedOrders.length ? requestedOrders : rowOrders),
    ]);

    if (orders.length > 1) {
      openSchedulingWriteConfirmationCard("scheduling.batch_schedule.confirm", {
        ...values,
        orders,
        batchScope: "explicit_orders",
        action: "run",
        preplanSessionId: values.sessionId,
        preplanSource: "embedded_preplan",
      });
      return;
    }

    const order = explicitOrder ?? orders[0];
    if (!order) {
      appendLocalAssistantMessage(
        "预排结果里没有可用于正式排产的工单号，请重新生成预排产或直接说“对当前待排产工单做批量排产”。",
        "排产确认",
      );
      return;
    }
    const matchingRow = rows.find((row) => getString(row.order) === order) ?? rows[0];
    const mold = getString(values.mold) ?? getString(matchingRow?.mold);
    const part =
      schedulingPartWithMold(mold, getString(values.part)) ??
      schedulingPartWithMold(mold, getString(values.partNo)) ??
      schedulingPartWithMold(mold, getString(matchingRow?.part));
    openSchedulingWriteConfirmationCard("scheduling.formal_schedule.confirm", {
      ...values,
      order,
      mold,
      part,
      action: "run",
      preplanSessionId: values.sessionId,
      preplanSource: "embedded_preplan",
    });
  }

  function openEmbeddedPreplanModal(submission: InteractionSubmission, values: Record<string, unknown>) {
    const selectedValue = String(submission.value ?? "operations");
    if (selectedValue === "outsourceChoice") {
      openEmbeddedOutsourceChoiceCard(values);
      return;
    }
    if (selectedValue === "formalSchedule") {
      openFormalScheduleFromEmbeddedPreplan(values);
      return;
    }
    const selected = selectedValue as EmbeddedPreplanModalKind;
    const stats = getRecordArray(values.stats);
    const title = getString(values.title) ?? "预排产分析";
    const section =
      selected === "timeline"
        ? getRecord(values.timelineSection)
        : selected === "outsource"
          ? getRecord(values.outsourceSection)
          : getRecord(values.operationSection);
    const supplierSection = selected === "outsource" ? getRecord(values.supplierSection) : null;
    const fallbackTitle =
      selected === "timeline" ? "预排时间线" : selected === "outsource" ? "委外判断" : "工序明细";
    setEmbeddedPreplanModal({
      kind: selected,
      title: `${title} - ${fallbackTitle}`,
      stats: stats as NonNullable<MessageWidget["stats"]>,
      sections: section
        ? [
            section as NonNullable<MessageWidget["sections"]>[number],
            ...(supplierSection ? [supplierSection as NonNullable<MessageWidget["sections"]>[number]] : []),
          ]
        : [
            {
              title: fallbackTitle,
              rows: [],
              emptyText: selected === "outsource" ? "本次预排没有委外工序或额外委外建议" : "暂无预排明细",
            },
          ],
    });
  }

  function handleInteractionSubmit(submission: InteractionSubmission) {
    const actionType = String(submission.interaction.actionType ?? submission.interaction.id ?? "unknown").trim();
    const interactionKey = interactionIdentity(submission.interaction);
    const currentState = getInteractionState(submission.interaction);
    if (currentState?.submitted || currentState?.submitting) {
      return;
    }
    const rawSubmitValue = String(submission.value ?? "").trim();
    if (rawSubmitValue === "__cancel" || rawSubmitValue === "cancel") {
      setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
      appendLocalAssistantMessage(
        actionType.startsWith("scheduling.") ? "已取消，本次不会提交排产。" : "已取消，本次不会提交操作。",
        "操作取消",
      );
      touchSession(sessionId);
      return;
    }
    const values = {
      ...(submission.interaction.values ?? {}),
      ...(submission.values ?? {}),
      ...(actionType === "account.permission.apply" ? {} : interactionValuePayload(submission.value)),
    };
    if (actionType === "account.permission.apply") {
      if (submission.value === "confirm") {
        values.accepted = true;
      } else if (submission.value === "cancel") {
        values.accepted = false;
        values.action = "cancel";
      }
    }
    if (actionType === "warehouse.query.select_warehouse") {
      const prompt = warehouseSelectionPrompt(submission);
      if (!prompt) {
        appendLocalAssistantMessage("请选择一个仓库后再查看零件明细。", "仓库查询");
        return;
      }
      setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
      queuePreparedMessage(prompt);
      return;
    }
    if (actionType === "embedded.preplan.open") {
      openEmbeddedPreplanModal(submission, values);
      return;
    }
    if (actionType === "embedded.outsource.choose") {
      handleEmbeddedOutsourceChoice(values, interactionKey);
      return;
    }
    if (actionType === "scheduling.view.open") {
      openSchedulingViewDialog(values);
      return;
    }
    if (actionType === "scheduling.outsource_modal.open") {
      openSchedulingViewDialog(values);
      return;
    }
    if (actionType === "scheduling.route_adjustment_modal.open") {
      openSchedulingViewDialog(values);
      return;
    }
    if (actionType === "management.exception_report.submit" || actionType === "management.exception_report.open") {
      void executeProductionExceptionReport(values, interactionKey);
      return;
    }
    if (actionType === "procurement.supplier_exception.submit") {
      void executeSupplierOrderExceptionReport(values, interactionKey);
      return;
    }
    if (actionType === "management.mold_outsource.confirm") {
      void executeMoldWholeOutsource(values, interactionKey);
      return;
    }
    if (actionType.startsWith("scheduling.") && submission.value !== undefined) {
      values.selectedValue = submission.value;
    }
    if (actionType.startsWith("scheduling.")) {
      values.actionType = actionType;
    }
    if (actionType === "scheduling.preplan.select" && maybeOpenSchedulingSelectionConfirmation(submission, values)) {
      setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
      touchSession(sessionId);
      return;
    }
    if (actionType === "scheduling.preplan.select") {
      const selectedValue = String(values.selectedValue ?? submission.value ?? "").trim();
      if (!["view_outsource", "recalculate"].includes(selectedValue)) {
        appendLocalAssistantMessage(
          "这个预排产选择暂不支持直接提交。正式排产需要通过确认卡二次确认。",
          "排产确认",
        );
        setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
        touchSession(sessionId);
        return;
      }
    }
    if (isSchedulingConfirmAction(actionType)) {
      setWorkflowSubmitting(true);
      setSubmittingInteractionKey(interactionKey);
      void submitSchedulingInteraction(sessionId, values)
        .then(() => {
          setSubmittedInteractionKeys((current) => new Set(current).add(interactionKey));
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
      return;
    }
    setWorkflowSubmitting(true);
    setSubmittingInteractionKey(interactionKey);
    const request =
      actionType === "procurement.design_import.confirm"
        ? confirmProcurementDesignImport(sessionId, values)
        : actionType === "procurement.approval.detail.open"
          ? openProcurementApprovalDetail(sessionId, values)
          : actionType === "procurement.approval.action"
            ? submitProcurementApprovalAction(sessionId, values)
            : actionType === "account.permission.apply"
              ? submitAccountPermissionApply(sessionId, values)
              : actionType === "scheduling.preplan.preview"
                ? runSchedulingPreplan(sessionId, values)
                : actionType.startsWith("scheduling.")
                  ? submitSchedulingInteraction(sessionId, values)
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

  function renderConversationTimelineItem(item: ConversationTimelineItem) {
    if (item.kind === "message" && isSilentApprovalDetailMessage(item.message)) {
      return (
        <AiRichMessage
          content={item.message.content}
          interaction={item.message.interaction}
          interactionState={getInteractionState(item.message.interaction)}
          autoOpenApprovalDialog={
            approvalDetailOpenAfterSeqRef.current !== null &&
            (item.message.seq ?? 0) > approvalDetailOpenAfterSeqRef.current
          }
          meta={item.message.meta}
          metrics={item.message.metrics}
          reasoningContent={item.message.reasoningContent}
          role={item.message.role}
          streaming={item.message.streaming}
          uiActions={mergeUiActionsWithSuggestions(
            item.message,
            []
          )}
          widgets={item.message.widgets}
          onUiActionClick={handleUiActionClick}
          onInteractionSubmit={handleInteractionSubmit}
        />
      );
    }

    if (item.kind === "message") {
      return (
        <article className="message-row" data-message-id={item.message.id} data-role={item.message.role}>
          <div className="message-avatar" data-role={item.message.role}>
            {item.message.role === "assistant" ? <Bot size={17} /> : <UserRound size={17} />}
          </div>
          <div className="message-bubble" data-role={item.message.role}>
            <AiRichMessage
              content={item.message.content}
              interaction={item.message.interaction}
              interactionState={getInteractionState(item.message.interaction)}
              autoOpenApprovalDialog={
                approvalDetailOpenAfterSeqRef.current !== null &&
                (item.message.seq ?? 0) > approvalDetailOpenAfterSeqRef.current
              }
              meta={item.message.meta}
              metrics={item.message.metrics}
              reasoningContent={item.message.reasoningContent}
              role={item.message.role}
              streaming={item.message.streaming}
              uiActions={mergeUiActionsWithSuggestions(
                item.message,
                []
              )}
              widgets={item.message.widgets}
              onUiActionClick={handleUiActionClick}
              onInteractionSubmit={handleInteractionSubmit}
            />
          </div>
        </article>
      );
    }

    if (item.kind === "supplier-order") {
      return (
        <SupplierOrderSessionPanel
          assignment={item.order}
          onOpenExceptionReport={openSupplierOrderExceptionReportCard}
        />
      );
    }

    if (item.kind === "buyer-quote") {
      return <BuyerQuoteNotificationPanel notification={item.notification} onOpen={setSelectedBuyerQuote} />;
    }

    return (
      <BuyerProcurementTaskPanel
        busy={workflowSubmitting}
        task={item.task}
        onPublish={publishBuyerTaskInquiry}
      />
    );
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
        {showRoleSessionContext ? (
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
            ) : showRoleFeatureLabels ? (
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
            quoteItems={allBuyerQuoteTimelineItems}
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
        {showApprovalInboxPanel && approvalInbox ? (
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
              uiActions={mergeUiActionsWithSuggestions(
                item.message,
                []
              )}
              widgets={item.message.widgets}
              onUiActionClick={handleUiActionClick}
              onInteractionSubmit={handleInteractionSubmit}
            />
          ) : item.kind === "message" ? (
            <article className="message-row" data-role={item.message.role} key={item.key}>
              <div className="message-avatar" data-role={item.message.role}>
                {item.message.role === "assistant" ? <Bot size={17} /> : <UserRound size={17} />}
              </div>
              <div className="message-bubble" data-role={item.message.role}>
                {(() => {
                  const designPreview = designUploadPreviewForMessage(item.message, designUploadPreviews);
                  const costSheetPreview = costSheetPreviewForMessage(item.message, costSheetPreviewsByMessageId);
                  const showWorkOrderGenerationPanel = item.key === workOrderGenerationAnchorKey;
                  const showGeneratedWorkOrderCard = item.key === generatedWorkOrderAnchorKey;
                  return (
                    <>
                      <AiRichMessage
                        content={item.message.content}
                        interaction={item.message.interaction}
                        interactionState={getInteractionState(item.message.interaction)}
                        autoOpenApprovalDialog={
                          approvalDetailOpenAfterSeqRef.current !== null &&
                          (item.message.seq ?? 0) > approvalDetailOpenAfterSeqRef.current
                        }
                        beforeInteraction={
                          designPreview ? (
                            <DesignUploadFilePreview preview={designPreview} />
                          ) : costSheetPreview ? (
                            <CostSheetPreviewCard preview={costSheetPreview} onOpen={setSelectedCostSheetPreview} />
                          ) : undefined
                        }
                        meta={item.message.meta}
                        metrics={item.message.metrics}
                        reasoningContent={item.message.reasoningContent}
                        role={item.message.role}
                        streaming={item.message.streaming}
                        uiActions={mergeUiActionsWithSuggestions(
                          item.message,
                          []
                        )}
                        widgets={withoutCostSheetPreviewWidgets(item.message.widgets)}
                        onUiActionClick={handleUiActionClick}
                        onInteractionSubmit={handleInteractionSubmit}
                      />
                      {showWorkOrderGenerationPanel ? (
                        <ProductionWorkOrderGenerationCard
                          state={workOrderGenerationPanel}
                          onRefresh={refreshProductionWorkOrderGenerationPanel}
                          onSubmit={submitProductionWorkOrderGeneration}
                          onToggle={toggleProductionWorkOrderCandidate}
                          onToggleAll={toggleAllProductionWorkOrderCandidates}
                        />
                      ) : null}
                      {showGeneratedWorkOrderCard ? <GeneratedWorkOrdersCard state={generatedWorkOrderCard} /> : null}
                    </>
                  );
                })()}
              </div>
            </article>
          ) : item.kind === "supplier-order" ? (
            <article className="message-row workflow-message-row" data-role="assistant" key={item.key}>
              <div className="message-avatar" data-role="assistant">
                <Bot size={17} />
              </div>
              <div className="message-bubble workflow-message-bubble" data-role="assistant">
                <SupplierOrderSessionPanel
                  assignment={item.order}
                  onOpenExceptionReport={openSupplierOrderExceptionReportCard}
                />
              </div>
            </article>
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
        {renderMoldZipProgressCard()}
        {!workOrderGenerationAnchorKey ? renderWorkOrderGenerationPanel() : null}
        {!generatedWorkOrderAnchorKey ? renderGeneratedWorkOrderCard() : null}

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
            <span>{supplierPrompt.deliveryDate ?? "ERP 未返回"}</span>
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

      {selectedCostSheetPreview ? (
        <CostSheetPreviewModal
          preview={selectedCostSheetPreview}
          onClose={() => setSelectedCostSheetPreview(null)}
        />
      ) : null}

      {embeddedPreplanModal ? (
        <div className="embedded-preplan-dialog-backdrop" role="presentation" onClick={() => setEmbeddedPreplanModal(null)}>
          <section
            aria-modal="true"
            className="embedded-preplan-dialog"
            role="dialog"
            onClick={(event) => event.stopPropagation()}
          >
            <header className="embedded-preplan-dialog-header">
              <div>
                <span>预排产分析</span>
                <h2>{embeddedPreplanModal.title}</h2>
              </div>
              <button aria-label="关闭" type="button" onClick={() => setEmbeddedPreplanModal(null)}>
                ×
              </button>
            </header>
            {embeddedPreplanModal.stats.length > 0 ? (
              <div className="embedded-preplan-dialog-stats">
                {embeddedPreplanModal.stats.map((stat, index) => (
                  <div key={`${stat.label ?? index}`}>
                    <span>{stat.label ?? ""}</span>
                    <strong>{stat.value ?? "-"}</strong>
                  </div>
                ))}
              </div>
            ) : null}
            <div className="embedded-preplan-dialog-body">
              {embeddedPreplanModal.sections.map((section, sectionIndex) => {
                const columns = getRecordArray(section.columns);
                const rows = getRecordArray(section.rows);
                return (
                  <section className="embedded-preplan-section" key={`${section.title ?? sectionIndex}`}>
                    <div className="embedded-preplan-section-heading">
                      <strong>{section.title ?? "明细"}</strong>
                      <span>
                        共 {section.total ?? rows.length} {section.unit ?? "条"}
                        {section.truncated ? "，已截取展示" : ""}
                      </span>
                    </div>
                    {rows.length > 0 && columns.length > 0 ? (
                      <div className="embedded-preplan-table-wrap">
                        <table className="embedded-preplan-table">
                          <thead>
                            <tr>
                              {columns.map((column, columnIndex) => (
                                <th key={getString(column.key) ?? getString(column.prop) ?? columnIndex}>
                                  {getString(column.label) ?? getString(column.key) ?? getString(column.prop) ?? "-"}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {rows.map((row, rowIndex) => (
                              <tr key={rowIndex}>
                                {columns.map((column, columnIndex) => {
                                  const key = getString(column.key) ?? getString(column.prop) ?? "";
                                  return <td key={`${key}-${columnIndex}`}>{String(row[key] ?? "-")}</td>;
                                })}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    ) : (
                      <div className="embedded-preplan-empty">{section.emptyText ?? "暂无明细"}</div>
                    )}
                  </section>
                );
              })}
            </div>
          </section>
        </div>
      ) : null}

      {!todoOnly ? (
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
              ? t(settings, "可上传五金/钢料料单或修模改模图纸，也可以输入设计侧补充说明...")
              : moldZipUploadEnabled
                ? t(settings, "可上传模具 ZIP 或核算清单，导入/预览结果会在会话卡片里显示，也可以输入排产侧问题...")
                : outsourceConversationEnabled
                  ? t(settings, "输入消息，查询委外项目、工单进度或加工商协同状态...")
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
                <div className="design-sheet-type-toggle" role="radiogroup" aria-label="设计上传类型">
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
                  accept={designUploadAccept(designSheetType)}
                  onChange={handleFileChange}
                />
                <button
                  className="chat-icon-button"
                  disabled={busy || uploadingFile}
                  type="button"
                  aria-label={t(settings, designUploadActionLabel(designSheetType))}
                  title={t(settings, designUploadActionLabel(designSheetType))}
                  onClick={handleAttachClick}
                >
                  {uploadingFile ? <Loader2 className="spin" size={18} /> : <Paperclip size={18} />}
                </button>
              </>
            ) : moldZipUploadEnabled ? (
              <>
                <div className="design-sheet-type-toggle" role="radiogroup" aria-label="排产上传类型">
                  {PRODUCTION_UPLOAD_TYPES.map((option) => (
                    <button
                      aria-checked={productionUploadType === option.value}
                      className="design-sheet-type-button"
                      data-active={productionUploadType === option.value}
                      disabled={busy || uploadingFile || (option.value === "mold_zip" && moldZipImportRunning)}
                      key={option.value}
                      role="radio"
                      type="button"
                      onClick={() => setProductionUploadType(option.value)}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>
                <input
                  ref={fileInputRef}
                  hidden
                  type="file"
                  accept={productionUploadAccept(productionUploadType)}
                  onChange={handleFileChange}
                />
                <button
                  className="chat-icon-button"
                  disabled={busy || uploadingFile || (productionUploadType === "mold_zip" && moldZipImportRunning)}
                  type="button"
                  aria-label={t(settings, productionUploadActionLabel(productionUploadType))}
                  title={t(settings, productionUploadActionLabel(productionUploadType))}
                  onClick={handleAttachClick}
                >
                  {uploadingFile || (productionUploadType === "mold_zip" && moldZipImportRunning) ? (
                    <Loader2 className="spin" size={18} />
                  ) : (
                    <Paperclip size={18} />
                  )}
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
      ) : null}
    </section>
  );
}
