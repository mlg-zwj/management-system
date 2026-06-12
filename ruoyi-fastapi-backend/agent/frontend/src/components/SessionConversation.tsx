"use client";

/**
 * 会话完整聊天界面，包含文件上传、采购决策提示、用户/助手消息
 * 和实时工作流事件。
 */

import {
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

type PurchaseWorkbenchAction = "materials" | "followup";

type PurchaseWorkbenchStatusTone = "pending" | "active" | "success" | "done" | "muted";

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
  details: PurchaseWorkbenchDetail[];
  contextLines: string[];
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
    return `${parsedMatch[1]}，可提交采购申请。`;
  }
  const duplicateMatch = content.match(/^(设计文件\s+.+?)\s+已解析，但存在\s+\d+\s+个异常：duplicate upload:\s*([A-Za-z0-9_.-]+)。请修正后再上传。$/i);
  if (duplicateMatch) {
    return `${duplicateMatch[1]} 检测到重复上传，已存在采购申请：${duplicateMatch[2]}，请勿重复提交。`;
  }
  const importedMatch = content.match(/^已生成采购申请，requestId：[^，。]+，requestNo：([^。]+)。.*$/);
  if (importedMatch) {
    return `已提交采购申请：${importedMatch[1]}。`;
  }
  return content;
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
  const value = sessionState?.supplier_order;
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
      upsertAssistantStream(
        id,
        { content: content ? normalizeDesignImportAssistantContent(content) : `${previous}${delta}`, streaming: true },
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
    ["orderDetailId", "order_detail_id", "purchaseOrderDetailId", "purchase_order_detail_id", "detailId", "detail_id"],
  );
  if (explicitId) {
    return `id:${explicitId}`;
  }
  return purchaseWorkbenchDetailWeakIdentity(row);
}

function purchaseWorkbenchDetailWeakIdentity(row: Record<string, unknown>) {
  return [
    "fallback",
    firstCompactText([row], ["materialName", "material_name", "partName", "part_name", "itemName", "name"]) ?? "",
    firstCompactText([row], ["specification", "specificationText", "specification_text", "spec"]) ?? "",
    firstCompactText([row], ["quantity", "qty", "orderQuantity", "order_quantity"]) ?? "",
  ].join(":");
}

function purchaseWorkbenchDetailCompleteness(row: Record<string, unknown>) {
  return [
    "orderDetailId",
    "purchaseOrderDetailId",
    "partNo",
    "part_no",
    "materialNo",
    "material_no",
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

  if (["待拆单", "待询价", "待下单"].includes(procurementStatusLabel)) {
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

  if (
    ["submitted_to_erp", "quote_submitted_to_erp", "accepted", "closed", "completed", "done"].includes(normalized) ||
    stage === "purchase" ||
    hasAssignmentStatus(["submitted_to_erp", "accepted"])
  ) {
    return { label: "跟单中", tone: "done" };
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
  if (
    ["quote_collecting", "published", "awaiting_quote", "inquiry_sent"].includes(normalized) ||
    priceStatus === "requires_quote" ||
    hasAssignmentStatus(["published"])
  ) {
    return { label: "待询价", tone: "active" };
  }
  if (["pending_split", "pending", "draft", "created", ""].includes(normalized)) {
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
    group.deadlineLabel ? `订单交期：${group.deadlineLabel}` : "",
    `发货进度：${group.progressLabel}`,
    `当前状态：${group.statusLabel}`,
    group.supplierName ? `相关供应商：${group.supplierName}` : "",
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
}) {
  const totalCount = Math.max(0, Math.round(input.totalCount));
  const completedCount = Math.min(
    totalCount,
    Math.max(0, Math.round(input.completedCount ?? 0)),
  );
  const progressPercent = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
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
    details: input.details ?? [],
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
    const groupDetails = purchaseWorkbenchEffectiveDetails(group, details);
    const totalCount =
      firstPositiveNumber([group], ["detailCount", "itemCount", "materialCount"]) ??
      splitGroupDetailCount(group, details) ??
      groupDetails.length;
    const groupSourceRecords = expandPurchaseWorkbenchRecords([group, ...sourceRecords]);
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
    }),
  );
}

function purchaseStatusRank(tone: PurchaseWorkbenchStatusTone) {
  return { muted: 0, pending: 1, active: 2, success: 3, done: 4 }[tone];
}

function aggregatePurchaseStatus(groups: PurchaseWorkbenchGroup[]) {
  if (groups.length === 0) {
    return { label: "暂无状态", tone: "muted" as PurchaseWorkbenchStatusTone };
  }
  if (groups.every((group) => group.statusTone === "done")) {
    return { label: "跟单中", tone: "done" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "success")) {
    return { label: "待下单", tone: "success" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "active")) {
    return { label: "待询价", tone: "active" as PurchaseWorkbenchStatusTone };
  }
  if (groups.some((group) => group.statusTone === "pending")) {
    return { label: "待拆单", tone: "pending" as PurchaseWorkbenchStatusTone };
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
    if (!current || purchaseStatusRank(group.statusTone) >= purchaseStatusRank(current.statusTone)) {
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
    ["purchase_user", "buyer", "purchaser", "purchase_manager", "purchase_supervisor"].includes(roleKey)
  );
}

function purchaseWorkbenchActionLabel(action: PurchaseWorkbenchAction) {
  if (action === "materials") {
    return "物料分析";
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
  return `${queryGuard}\n请分析采购工作台中 ${path} 的现有物料。${queryInstruction}输出时按“物料、总数、已发、已入”的口径说明订单内容、发货/入库差异、风险和下一步建议。\n已知上下文：${context}。\n${snapshot}`;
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

function buyerProcurementTaskLabel(task: BuyerProcurementTask) {
  return plainText(task.requestNo ?? task.orderNo, "");
}

function isVisibleBuyerProcurementTask(task: BuyerProcurementTask) {
  const label = buyerProcurementTaskLabel(task);
  return task.status === "pending_split" && label.startsWith("PR");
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

function PurchaseWorkbenchPanel({
  busy,
  error,
  loading,
  snapshot,
  onAction,
  onRefresh,
}: {
  busy: boolean;
  error: string;
  loading: boolean;
  snapshot: PurchaseWorkbenchSnapshot;
  onAction: (group: PurchaseWorkbenchGroup, action: PurchaseWorkbenchAction) => void;
  onRefresh: () => void;
}) {
  const [expandedProjects, setExpandedProjects] = useState<Record<string, boolean>>({});
  const [expandedOrders, setExpandedOrders] = useState<Record<string, boolean>>({});
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({});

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
    setExpandedGroups((current) => ({ ...current, [id]: !(current[id] ?? false) }));
  }

  return (
    <section className="workflow-action-panel purchase-workbench-panel">
      <div className="purchase-workbench-alert">
        <div className="purchase-workbench-alert-icon">
          <ClipboardList size={17} />
        </div>
        <div>
          <strong>
            {loading
              ? "正在同步采购数据"
              : snapshot.followupCount > 0
                ? `${snapshot.followupCount}个订单有待跟进事项`
                : "当前没有待跟进订单"}
          </strong>
          <span>{loading ? "请稍候" : `共 ${snapshot.groupCount} 个物料组`}</span>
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
      {snapshot.groupCount > 0 ? (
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
                  {project.orders.map((order) => (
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
                        <div className="purchase-workbench-group-list">
                          {order.groups.map((group) => (
                            <div className="purchase-workbench-group" key={group.id}>
                              <div className="purchase-workbench-group-main">
                                <div className="purchase-workbench-group-title">
                                  <strong>{group.ruleLabel || group.label}</strong>
                                </div>
                                <span>{group.progressLabel}</span>
                                <span>{group.details.length}条明细</span>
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
                                <button
                                  disabled={busy}
                                  type="button"
                                  onClick={() => onAction(group, "materials")}
                                >
                                  <ClipboardList size={14} />
                                  <span>分析</span>
                                </button>
                                <button
                                  disabled={busy}
                                  type="button"
                                  onClick={() => onAction(group, "followup")}
                                >
                                  <RefreshCw size={14} />
                                  <span>跟单</span>
                                </button>
                              </div>
                              {isGroupExpanded(group.id) ? (
                                <div className="purchase-workbench-detail-table-wrap">
                                  {group.details.length > 0 ? (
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
                                            <td>{detail.totalQuantityLabel}</td>
                                            <td>{detail.deliveredQuantityLabel}</td>
                                            <td>{detail.inboundQuantityLabel}</td>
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
                              ) : null}
                            </div>
                          ))}
                        </div>
                      ) : null}
                    </section>
                  ))}
                </div>
              ) : null}
            </section>
          ))}
        </div>
      ) : null}
      {!loading && snapshot.groupCount === 0 ? (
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
    receiveSites[0] ??
    BUYER_RECEIVE_SITE_FALLBACKS[0]
  );
}

function normalizeRegion(value: unknown) {
  return typeof value === "string" ? value.trim().toLowerCase() : "";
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
  return receiveSites[0]?.value ?? BUYER_RECEIVE_SITE_FALLBACKS[0].value;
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
          <strong>{task.orderNo ?? task.requestNo ?? "待拆单采购任务"}</strong>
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
}: {
  sessionId: string;
  events: StandardEvent[];
  connectionStatus: string;
  sessionState?: Record<string, unknown>;
  defaultOpenPurchaseWorkbench?: boolean;
}) {
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [uploadingFile, setUploadingFile] = useState(false);
  const [designSheetType, setDesignSheetType] = useState<DesignUploadSheetType>("hardware");
  const [pendingAttachments, setPendingAttachments] = useState<AttachmentRef[]>([]);
  const [localMessages, setLocalMessages] = useState<ChatMessage[]>([]);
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
  const [purchaseWorkbenchOpen, setPurchaseWorkbenchOpen] = useState(defaultOpenPurchaseWorkbench);
  const [purchaseWorkbenchOrders, setPurchaseWorkbenchOrders] = useState<ProcurementPurchaseOrder[]>([]);
  const [purchaseWorkbenchLoading, setPurchaseWorkbenchLoading] = useState(false);
  const [purchaseWorkbenchError, setPurchaseWorkbenchError] = useState("");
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
  const approvalBootstrapRef = useRef("");
  const approvalDetailOpenAfterSeqRef = useRef<number | null>(null);
  const approvalInbox = useMemo(
    () => currentApprovalInbox(effectiveSessionState, approvalProfile),
    [approvalProfile, effectiveSessionState],
  );

  useEffect(() => {
    let cancelled = false;
    if (!canShowPurchaseWorkbench) {
      setPurchaseWorkbenchOpen(false);
      setPurchaseWorkbenchOrders([]);
      setPurchaseWorkbenchError("");
      setPurchaseWorkbenchLoading(false);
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
    if (!capability.buyerTasks) {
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
  }, [capability.buyerTasks, sessionId]);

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
    return compactApprovalMessages([...buildEventMessages(events, settings), ...localMessages]);
  }, [events, localMessages, settings]);
  const completedDesignImportKeys = useMemo(
    () => completedDesignImportIdempotencyKeys(events, effectiveSessionState),
    [events, effectiveSessionState],
  );
  const receiveSiteGroups = useMemo(() => latestReceiveSitePrompt(events), [events]);
  const supplierPrompt = useMemo(() => latestSupplierPrompt(events), [events]);
  const supplierOrderSession = useMemo(
    () => getSupplierOrderSession(effectiveSessionState),
    [effectiveSessionState],
  );
  const supplierOrderTimelineItems = useMemo(
    () => prioritizeSupplierOrderItems(
      getSupplierResidentOrderTimelineItems(effectiveSessionState, events),
      routeSupplierOrderId,
    ),
    [effectiveSessionState, events, routeSupplierOrderId],
  );
  const buyerQuoteTimelineItems = useMemo(
    () =>
      getBuyerQuoteTimelineItems(effectiveSessionState, events).filter(
        (item) => !locallySubmittedBuyerQuoteIds.has(item.id) && canSubmitBuyerQuote(item.notification),
      ),
    [effectiveSessionState, events, locallySubmittedBuyerQuoteIds],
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
        [],
        [],
      ),
    [messages, supplierOrderSession, supplierOrderTimelineItems],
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

  function queuePreparedMessage(messageContent: string, attachments: AttachmentRef[] = []) {
    const cleanContent = messageContent.trim();
    if (!cleanContent) {
      return;
    }
    setBusy(true);
    void sendMessage(sessionId, cleanContent, attachments)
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

  function handlePendingLaunch(launch: PendingSessionLaunch) {
    queuePreparedMessage(launch.content, launch.attachments ?? []);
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
    setWorkflowSubmitting(true);
    try {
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
      setPendingLaunch(session.session_id, { content });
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
      })
      .catch((error: unknown) => {
        setApprovalBootstrapReady(true);
        appendLocalAssistantMessage(
          error instanceof Error ? error.message : "主管审批待办读取失败",
          "审批待办",
        );
      })
      .finally(() => setWorkflowSubmitting(false));
  }, [approvalBootstrapEnabled, effectiveRoleResidentKey, sessionId]);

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

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();
    if (!content || busy || uploadingFile) {
      return;
    }
    setDraft("");
    queuePreparedMessage(content, pendingAttachments);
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
      .then(() => touchSession(sessionId))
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
      .then(() => touchSession(sessionId))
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
        if (actionType === "procurement.approval.action") {
          touchSession(sessionId);
        }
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
        setLocallyPublishedBuyerTaskIds((current) => new Set(current).add(task.id));
        appendLocalAssistantMessage(buyerTaskPublishMessage(task, result), "采购分流");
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
    <section className="chat-window">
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
            snapshot={purchaseWorkbenchSnapshot}
            onAction={openPurchaseWorkbenchChat}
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
        {timelineItems.map((item) =>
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
            <article className="message-row" data-role={item.message.role} key={item.key}>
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
                  uiActions={item.message.uiActions}
                  widgets={item.message.widgets}
                  onInteractionSubmit={handleInteractionSubmit}
                />
              </div>
            </article>
          ) : item.kind === "supplier-order" ? (
            <article className="message-row workflow-message-row" data-role="assistant" key={item.key}>
              <div className="message-avatar" data-role="assistant">
                <Bot size={17} />
              </div>
              <div className="message-bubble workflow-message-bubble" data-role="assistant">
                <SupplierOrderSessionPanel assignment={item.order} />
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

      {selectedBuyerQuote ? (
        <BuyerQuoteDetailDialog
          busy={workflowSubmitting}
          notification={selectedBuyerQuote}
          onClose={() => setSelectedBuyerQuote(null)}
          onSubmitQuotes={submitBuyerQuotes}
        />
      ) : null}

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
    </section>
  );
}
