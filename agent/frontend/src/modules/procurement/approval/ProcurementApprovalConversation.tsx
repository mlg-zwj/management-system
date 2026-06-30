"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import {
  CheckCircle2,
  ClipboardCheck,
  FileSearch,
  RefreshCw,
  X,
  XCircle,
} from "lucide-react";
import type {
  InteractionRequest,
  InteractionState,
  InteractionSubmission,
  MessageWidgetColumn,
  MessageWidget,
  MessageWidgetSection,
} from "@/components/AiRichMessage";
import {
  bootstrapProcurementApproval,
  openProcurementApprovalDetail,
  releaseDesignOrderDraftItemScrapDecision,
  releaseDesignOrderItemScrapDecision,
  saveDesignOrderDraftItemScrapDecision,
  saveDesignOrderItemScrapDecision,
} from "@/lib/api";
import { agentProxyPath, authHeaders } from "@/lib/apiTransport";

export type ApprovalProfile = "design_manager" | "purchase_manager" | "general_manager_price";

export type ApprovalTodoRow = {
  requestId: string;
  requestNo: string;
  title: string;
  instanceId?: string;
  taskId?: string;
  sourceMode?: string;
  approvalIds?: string[];
};

export type ApprovalInbox = {
  profile: ApprovalProfile;
  label: string;
  rows: ApprovalTodoRow[];
  total: number;
  updatedAt?: string | null;
};

export type ApprovalDrawerDetail = {
  profile: ApprovalProfile;
  messageId: string;
  widget: MessageWidget;
  interaction: InteractionRequest;
};

type ApprovalMessageLike = {
  id: string;
  role: string;
  content: string;
  seq?: number;
  meta?: string | null;
  widgets?: MessageWidget[];
  interaction?: InteractionRequest | null;
  uiActions?: unknown[];
  reasoningContent?: unknown;
};

type ApprovalImagePreview = {
  title: string;
  url: string;
  sourceUrl: string;
  canEmbed: boolean;
  isImage: boolean;
  mimeType?: string | null;
  loading?: boolean;
  error?: string;
  objectUrl?: string;
};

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

function getBooleanLike(value: unknown): boolean | null {
  if (typeof value === "boolean") {
    return value;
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

function plainText(value: unknown, fallback = "-") {
  if (value === null || value === undefined || value === "") {
    return fallback;
  }
  return String(value);
}

export function approvalStateKey(profile: ApprovalProfile) {
  if (profile === "purchase_manager") return "purchase_manager_approval";
  if (profile === "general_manager_price") return "general_manager_price_approval";
  return "design_order_transfer";
}

export function approvalProfileLabel(profile: ApprovalProfile) {
  if (profile === "purchase_manager") return "采购主管审批";
  if (profile === "general_manager_price") return "价格审批";
  return "设计主管审批";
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
    return [
      {
        requestId: String(requestId),
        requestNo: plainText(row.requestNo ?? row.businessNo ?? row.orderNo, `审批 ${requestId}`),
        title: plainText(row.title ?? row.moldCode ?? row.moldNo ?? row.applyUserName, ""),
        instanceId:
          row.instanceId === null || row.instanceId === undefined || row.instanceId === ""
            ? undefined
            : String(row.instanceId),
        taskId:
          row.taskId === null || row.taskId === undefined || row.taskId === ""
            ? undefined
            : String(row.taskId),
        sourceMode:
          typeof row.sourceMode === "string" && row.sourceMode.trim()
            ? row.sourceMode
            : undefined,
        approvalIds: getApprovalIds(row.approvalIds ?? row.approval_ids),
      },
    ];
  });
}

function getApprovalIds(value: unknown): string[] | undefined {
  if (!Array.isArray(value)) {
    return undefined;
  }
  const ids = value
    .map((item) => String(item ?? "").trim())
    .filter(Boolean);
  return ids.length > 0 ? ids : undefined;
}

export function currentApprovalInbox(
  sessionState: Record<string, unknown> | undefined,
  profile: ApprovalProfile | null,
): ApprovalInbox | null {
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

export function approvalOpenPayload(row: ApprovalTodoRow) {
  return {
    requestId: row.requestId,
    requestNo: row.requestNo,
    instanceId: row.instanceId,
    taskId: row.taskId,
    sourceMode: row.sourceMode,
    approvalIds: row.approvalIds,
  };
}

function approvalRefreshPayload(row: ApprovalTodoRow) {
  return {
    requestId: row.requestId,
    requestNo: row.requestNo,
    instanceId: row.instanceId,
    sourceMode: row.sourceMode,
    approvalIds: row.approvalIds,
  };
}

export function useApprovalDrawerController({
  appendAssistantMessage,
  enabled,
  getInteractionState,
  latestEventSeq,
  messages,
  onDetailOpenSeq,
  profile,
  refreshAfterAction,
  sessionId,
  sessionState,
  setWorkflowSubmitting,
  submitInteraction,
  touchSession,
}: {
  appendAssistantMessage: (message: string, title: string) => void;
  enabled: boolean;
  getInteractionState: (interaction?: InteractionRequest) => InteractionState | undefined;
  latestEventSeq: number;
  messages: ApprovalMessageLike[];
  onDetailOpenSeq: (seq: number) => void;
  profile: ApprovalProfile | null;
  refreshAfterAction: (title: string) => Promise<unknown>;
  sessionId: string;
  sessionState: Record<string, unknown> | undefined;
  setWorkflowSubmitting: (value: boolean) => void;
  submitInteraction: (submission: InteractionSubmission) => void;
  touchSession: (sessionId: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [selectedRow, setSelectedRow] = useState<ApprovalTodoRow | null>(null);
  const [drawerError, setDrawerError] = useState("");
  const inbox = useMemo(() => currentApprovalInbox(sessionState, profile), [profile, sessionState]);
  const detail = useMemo(
    () => currentApprovalDrawerDetail(messages, profile, selectedRow),
    [messages, profile, selectedRow],
  );
  const actionState = getInteractionState(detail?.interaction);

  function refreshInbox() {
    if (!enabled) return;
    setDrawerError("");
    setWorkflowSubmitting(true);
    void bootstrapProcurementApproval(sessionId)
      .then(() => {
        touchSession(sessionId);
        return refreshAfterAction("审批待办");
      })
      .catch((error: unknown) => {
        appendAssistantMessage(error instanceof Error ? error.message : "审批待办刷新失败", "审批待办");
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  function openTodo(row: ApprovalTodoRow) {
    onDetailOpenSeq(latestEventSeq);
    setSelectedRow(row);
    setOpen(true);
    setDrawerError("");
    setWorkflowSubmitting(true);
    void openProcurementApprovalDetail(sessionId, approvalOpenPayload(row))
      .then(() => {
        touchSession(sessionId);
        return refreshAfterAction("审批待办");
      })
      .catch((error: unknown) => {
        setDrawerError(error instanceof Error ? error.message : "审批详情打开失败");
      })
      .finally(() => setWorkflowSubmitting(false));
  }

  function openTool() {
    setOpen(true);
    if (inbox?.rows.length === 1) openTodo(inbox.rows[0]);
  }

  function submitAction(submission: InteractionSubmission) {
    submitInteraction(submission);
    window.setTimeout(() => {
      if (profile === "general_manager_price") {
        refreshInbox();
        return;
      }
      if (selectedRow) {
        const refreshRow = { ...selectedRow, taskId: undefined };
        setSelectedRow(refreshRow);
        setOpen(true);
        setDrawerError("");
        setWorkflowSubmitting(true);
        void openProcurementApprovalDetail(sessionId, approvalRefreshPayload(refreshRow))
          .then(() => {
            touchSession(sessionId);
            return refreshAfterAction("审批待办");
          })
          .catch((error: unknown) => {
            setDrawerError(error instanceof Error ? error.message : "审批详情刷新失败");
          })
          .finally(() => setWorkflowSubmitting(false));
      } else {
        refreshInbox();
      }
    }, 900);
  }

  return {
    actionState,
    detail,
    drawerError,
    inbox,
    open,
    openTodo,
    openTool,
    refreshInbox,
    selectedRow,
    setOpen,
    submitAction,
  };
}

function isApprovalDetailWidget(widget: MessageWidget) {
  return (
    widget.type === "procurement.design_manager_approval.detail" ||
    widget.type === "procurement.purchase_manager_approval.detail" ||
    widget.type === "procurement.general_manager_price_approval.detail"
  );
}

export function currentApprovalDrawerDetail(
  messages: ApprovalMessageLike[],
  profile: ApprovalProfile | null,
  selectedRow?: ApprovalTodoRow | null,
): ApprovalDrawerDetail | null {
  if (!profile) {
    return null;
  }
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    const message = messages[index];
    if (approvalMessageProfile(message) !== profile) {
      continue;
    }
    const widget = message.widgets?.find(isApprovalDetailWidget);
    if (!widget || message.interaction?.actionType !== "procurement.approval.action") {
      continue;
    }
    if (selectedRow && !approvalDetailMatchesRow(message.interaction, selectedRow)) {
      continue;
    }
    return {
      profile,
      messageId: message.id,
      widget,
      interaction: message.interaction,
    };
  }
  return null;
}

function approvalDetailMatchesRow(interaction: InteractionRequest, row: ApprovalTodoRow) {
  const values = getRecord(interaction.values) ?? {};
  const requestId =
    values.requestId ?? values.businessId ?? values.designOrderId ?? values.orderId ?? values.id;
  const taskId = values.taskId ?? values.todoTaskId;
  const requestMatches =
    requestId === null || requestId === undefined || requestId === "" || String(requestId) === row.requestId;
  const taskMatches =
    !row.taskId || taskId === null || taskId === undefined || taskId === "" || String(taskId) === row.taskId;
  return requestMatches && taskMatches;
}

export function isSilentApprovalDetailMessage(message: ApprovalMessageLike) {
  return (
    message.role === "assistant" &&
    !message.content.trim() &&
    message.interaction?.actionType === "procurement.approval.action" &&
    Boolean(message.widgets?.some(isApprovalDetailWidget))
  );
}

function approvalMessageProfile(message: ApprovalMessageLike) {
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
  if (sources.includes("general_manager_price_approval") || sources.includes("价格审批")) {
    return "general_manager_price";
  }
  if (sources.includes("design_manager_approval") || sources.includes("设计主管")) {
    return "design_manager";
  }
  return "";
}

function isApprovalListMessage(message: ApprovalMessageLike) {
  const content = message.content.trim();
  return (
    message.role === "assistant" &&
    (message.interaction?.actionType === "procurement.approval.detail.open" ||
      /^已读取到\s+\d+\s+条(设计主管|采购主管)审批待办/.test(content) ||
      /^已读取到\s+\d+\s+条价格审批待办/.test(content) ||
      /^当前没有待处理的(设计主管|采购主管)审批待办。?$/.test(content) ||
      /^当前没有待处理的价格审批待办。?$/.test(content))
  );
}

function isApprovalDetailMessage(message: ApprovalMessageLike) {
  const content = message.content.trim();
  return (
    message.role === "assistant" &&
    (Boolean(message.widgets?.some(isApprovalDetailWidget)) ||
      /^已(读取|打开)(设计主管|采购主管)审批详情/.test(content) ||
      /^已(读取|打开)价格审批详情/.test(content))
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

function isSendFailureMessage(message: ApprovalMessageLike) {
  const meta = (message.meta ?? "").trim().toLowerCase();
  return message.role === "assistant" && (meta === "发送失败" || meta === "send failed");
}

function removeStaleSendFailureMessages<T extends ApprovalMessageLike>(messages: T[]) {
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

export function compactApprovalMessages<T extends ApprovalMessageLike>(messages: T[]): T[] {
  return removeStaleSendFailureMessages(messages)
    .filter((message) => {
      const profile = approvalMessageProfile(message);
      if (!profile) {
        return true;
      }
      if (isApprovalListMessage(message)) {
        return false;
      }
      if (isApprovalDetailMessage(message)) {
        return false;
      }
      return true;
    })
    .map((message) => {
      if (isApprovalListMessage(message) || isApprovalDetailMessage(message)) {
        return {
          ...message,
          content: "",
        } as T;
      }
      if (message.role === "assistant" && message.content) {
        return {
          ...message,
          content: normalizeApprovalResultContent(message.content),
        } as T;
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

export function CurrentApprovalInboxPanel({
  inbox,
  busy,
  onOpen,
  onOpenTool,
  onRefresh,
}: {
  inbox: ApprovalInbox;
  busy: boolean;
  onOpen: (row: ApprovalTodoRow) => void;
  onOpenTool: () => void;
  onRefresh: () => void;
}) {
  return (
    <section className="approval-current-panel" id="todo-approval-inbox">
      <div className="approval-current-header">
        <span className="approval-current-icon" data-active={inbox.rows.length > 0 ? "true" : "false"}>
          <ClipboardCheck size={18} />
        </span>
        <div>
          <strong>审批工具</strong>
          <span>
            {inbox.rows.length > 0
              ? `${inbox.label}待处理 ${inbox.rows.length} / ${inbox.total}`
              : `${inbox.label}暂无待处理审批`}
          </span>
        </div>
        <div className="approval-current-actions">
          <button disabled={busy} title="刷新待办" type="button" onClick={onRefresh}>
            <RefreshCw className={busy ? "spin" : undefined} size={16} />
          </button>
          <button title="打开审批工具" type="button" onClick={onOpenTool}>
            打开
          </button>
        </div>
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

function isWorkflowSection(section: MessageWidgetSection) {
  const title = plainText(section.title, "").toLowerCase();
  return /(审批|流程|节点|记录|progress|workflow|record|node)/i.test(title);
}

function sectionKey(section: MessageWidgetSection, index: number) {
  return `${section.title ?? "section"}-${index}`;
}

function getExtendedRecord(value: unknown): Record<string, unknown> {
  return getRecord(value) ?? {};
}

function approvalContextSections(detail: ApprovalDrawerDetail | null): MessageWidgetSection[] {
  if (!detail) {
    return [];
  }
  const widgetRecord = getExtendedRecord(detail.widget);
  const interactionValues = getExtendedRecord(detail.interaction.values);
  const directSections = (detail.widget.sections ?? []).filter(
    (section) => !isWorkflowSection(section) && !isMaterialDetailSection(section),
  );
  const cardSources = [
    widgetRecord.businessCards,
    widgetRecord.approvalContextCards,
    interactionValues.businessCards,
    interactionValues.approvalContextCards,
  ];
  const cardSections = cardSources.flatMap((source) => {
    if (!Array.isArray(source)) {
      return [];
    }
    return source.flatMap((item, index): MessageWidgetSection[] => {
      const record = getRecord(item);
      if (!record) {
        return [];
      }
      if (Array.isArray(record.sections)) {
        return getRecordArray(record.sections).map((section) => section as MessageWidgetSection);
      }
      return [
        {
          title: getString(record.title) ?? getString(record.name) ?? `审批上下文 ${index + 1}`,
          columns: getRecordArray(record.columns) as MessageWidgetSection["columns"],
          rows: getRecordArray(record.rows),
          total: getNumberLike(record.total) ?? undefined,
          emptyText: getString(record.emptyText) ?? "系统未返回上下文明细",
        },
      ];
    });
  });
  return dedupeSections(directSections.length > 0 ? directSections : cardSections);
}

function isMaterialDetailSection(section: MessageWidgetSection) {
  const title = plainText(section.title, "").trim();
  if (title.includes("物料明细") || title.includes("明细预览")) {
    return true;
  }
  const keys = new Set(
    (section.columns ?? [])
      .map((column) => String(column.key ?? column.prop ?? ""))
      .filter(Boolean),
  );
  return ["materialNo", "materialName", "specification", "quantity"].filter((key) => keys.has(key)).length >= 3;
}

function approvalMaterialSections(detail: ApprovalDrawerDetail | null): MessageWidgetSection[] {
  if (!detail) {
    return [];
  }
  return dedupeSections((detail.widget.sections ?? []).filter(isMaterialDetailSection));
}

function isPurchaseContextTitle(title: string) {
  return title.includes("采购");
}

function purchaseApprovalSections(sections: MessageWidgetSection[]): MessageWidgetSection[] {
  return sections.map((section) => ({
    ...section,
    title: "采购明细",
    columns: [
      { key: "seq", label: "序号" },
      { key: "materialNo", label: "编码" },
      { key: "materialName", label: "名称" },
      { key: "materialMark", label: "材质" },
      { key: "specification", label: "规格" },
      { key: "quantity", label: "数量" },
      { key: "statusLabel", label: "状态" },
      { key: "supplierName", label: "供应商" },
    ],
  }));
}

function approvalWorkflowSections(detail: ApprovalDrawerDetail | null): MessageWidgetSection[] {
  if (!detail) {
    return [];
  }
  const sections = detail.widget.sections ?? [];
  const workflowSections = sections.filter(isWorkflowSection);
  return workflowSections;
}

function dedupeSections(sections: MessageWidgetSection[]) {
  const seen = new Set<string>();
  return sections.filter((section) => {
    const key = JSON.stringify({
      title: section.title ?? "",
      rows: section.rows ?? [],
      columns: section.columns ?? [],
    });
    if (seen.has(key)) {
      return false;
    }
    seen.add(key);
    return true;
  });
}

function renderCell(value: unknown) {
  if (value === null || value === undefined || value === "") {
    return "-";
  }
  if (typeof value === "boolean") {
    return value ? "是" : "否";
  }
  return String(value);
}

function approvalCellLabel(value: unknown) {
  const record = getRecord(value);
  if (record) {
    return renderCell(
      record.name ??
        record.fileName ??
        record.filename ??
        record.originalFilename ??
        record.url ??
        record.href,
    );
  }
  return renderCell(value);
}

function approvalCellHref(value: unknown, column: MessageWidgetColumn, key: string) {
  const record = getRecord(value);
  const candidate = record
    ? record.url ?? record.href ?? record.fileUrl ?? record.file_url ?? record.previewUrl ?? record.preview_url
    : value;
  const text = typeof candidate === "string" ? candidate.trim() : "";
  if (!text) {
    return "";
  }
  if (/^https?:\/\//i.test(text)) {
    return text;
  }
  const columnText = `${key} ${column.label ?? ""}`.toLowerCase();
  const looksLikeFileColumn = /(url|href|link|file|drawing|preview|图纸|文件|链接|预览)/i.test(columnText);
  return text.startsWith("/") && looksLikeFileColumn ? text : "";
}

function renderApprovalCellContent(value: unknown, column: MessageWidgetColumn, key: string) {
  const label = approvalCellLabel(value);
  const href = approvalCellHref(value, column, key);
  if (!href || label === "-") {
    return label;
  }
  return (
    <a className="approval-drawer-cell-link" href={href} rel="noreferrer" target="_blank">
      {label === href ? "查看图纸" : label}
    </a>
  );
}

function approvalImageStatus(row: Record<string, unknown>) {
  const value = plainText(
    row.imageStatus ??
      row.image_status ??
      row.drawingFlag ??
      row.drawing_flag ??
      row["图片"] ??
      row["图纸"],
    "",
  ).trim();
  if (value) {
    return value;
  }
  return approvalImageSourceUrl(row) ? "有图" : "无图";
}

function approvalImageSourceUrl(row: Record<string, unknown>) {
  const value = plainText(
    row.imagePreviewUrl ??
      row.image_preview_url ??
      row.drawingPreviewUrl ??
      row.drawing_preview_url ??
      row.previewUrl ??
      row.preview_url ??
      row.imageDownloadUrl ??
      row.image_download_url ??
      row.drawingDownloadUrl ??
      row.drawing_download_url ??
      row.downloadUrl ??
      row.download_url,
    "",
  ).trim();
  if (!value || value === "-") {
    return "";
  }
  if (/^https?:\/\//i.test(value)) {
    return value;
  }
  return agentProxyPath(value.startsWith("/") ? value : `/${value}`);
}

function approvalImageTitle(row: Record<string, unknown>) {
  return plainText(
    row.imageFileName ??
      row.image_file_name ??
      row.drawingFileName ??
      row.drawing_file_name ??
      row.materialNo ??
      row.material_no ??
      row.materialName ??
      row.material_name,
    "图片预览",
  );
}

function approvalImageFileText(row: Record<string, unknown>) {
  return [
    row.imageFileName,
    row.image_file_name,
    row.drawingFileName,
    row.drawing_file_name,
    row.imagePreviewUrl,
    row.image_preview_url,
    row.drawingPreviewUrl,
    row.drawing_preview_url,
  ]
    .map((value) => plainText(value, "").trim())
    .filter(Boolean)
    .join(" ");
}

function approvalImageIsImage(row: Record<string, unknown>) {
  return /\.(png|jpe?g|webp|bmp)(?:$|\?)/i.test(approvalImageFileText(row));
}

function approvalImageMimeType(row: Record<string, unknown>) {
  const text = approvalImageFileText(row).toLowerCase();
  if (/\.png(?:$|\?)/i.test(text)) {
    return "image/png";
  }
  if (/\.jpe?g(?:$|\?)/i.test(text)) {
    return "image/jpeg";
  }
  if (/\.webp(?:$|\?)/i.test(text)) {
    return "image/webp";
  }
  if (/\.bmp(?:$|\?)/i.test(text)) {
    return "image/bmp";
  }
  if (/\.pdf(?:$|\?)/i.test(text)) {
    return "application/pdf";
  }
  return null;
}

async function fetchApprovalImageBlobUrl(url: string, fallbackMimeType?: string | null) {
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
  return URL.createObjectURL(shouldUseFallbackMimeType ? new Blob([blob], { type: fallbackMimeType }) : blob);
}

function isStatusColumn(column: MessageWidgetColumn, key: string) {
  const label = String(column.label ?? "").trim();
  return key.toLowerCase().includes("status") || label.includes("状态");
}

function rowIdentity(row: Record<string, unknown>, index: number) {
  return String(
    row.id ??
      row.detailId ??
      row.detail_id ??
      row.seq ??
      row.rowIndex ??
      row.row_index ??
      index,
  );
}

function ApprovalSectionTable({
  detail,
  onRefreshDetail,
  section,
  sessionId,
  variant = "default",
}: {
  detail: ApprovalDrawerDetail | null;
  onRefreshDetail: () => void;
  section: MessageWidgetSection;
  sessionId: string;
  variant?: "default" | "material";
}) {
  const rows = section.rows ?? [];
  const columns: MessageWidgetColumn[] =
    section.columns && section.columns.length > 0
      ? section.columns
      : rows.length > 0
      ? Object.keys(rows[0]).map((key) => ({ key, label: key }))
      : [];
  const [imagePreview, setImagePreview] = useState<ApprovalImagePreview | null>(null);

  useEffect(() => {
    const objectUrl = imagePreview?.objectUrl;
    return () => {
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }
    };
  }, [imagePreview?.objectUrl]);

  async function openImagePreview(preview: Omit<ApprovalImagePreview, "url" | "loading" | "error" | "objectUrl">) {
    if (!preview.canEmbed) {
      setImagePreview({ ...preview, url: preview.sourceUrl });
      return;
    }
    setImagePreview({ ...preview, url: "", loading: true });
    try {
      const objectUrl = await fetchApprovalImageBlobUrl(preview.sourceUrl, preview.mimeType);
      setImagePreview({ ...preview, url: objectUrl, objectUrl });
    } catch (error) {
      setImagePreview({
        ...preview,
        url: preview.sourceUrl,
        canEmbed: false,
        error: error instanceof Error ? error.message : "图片加载失败",
      });
    }
  }

  return (
    <section className={`approval-drawer-card${variant === "material" ? " approval-material-section" : ""}`}>
      <div className="approval-drawer-card-heading">
        <strong>{section.title ?? "明细"}</strong>
        {section.total !== null && section.total !== undefined ? <span>共 {section.total} 条</span> : null}
      </div>
      {rows.length > 0 && columns.length > 0 ? (
        <div className="approval-drawer-table-wrap">
          <table className="approval-drawer-table">
            <thead>
              <tr>
                {columns.map((column, index) => (
                  <th key={`${column.key ?? column.prop ?? column.label ?? "column"}-${index}`}>
                    {column.label ?? column.key ?? column.prop ?? "字段"}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, rowIndex) => (
                <tr key={`row-${rowIdentity(row, rowIndex)}`}>
                  {columns.map((column, columnIndex) => {
                    const key = column.key ?? column.prop ?? "";
                    const rawValue = tableCellValue(row, key);
                    const value = renderCell(rawValue);
                    return (
                      <td key={`${key || "column"}-${columnIndex}`}>
                        {key === "idleDecision" ? (
                          <IdleDecisionCell
                            detail={detail}
                            row={row}
                            sessionId={sessionId}
                            onChanged={onRefreshDetail}
                          />
                        ) : key === "imageStatus" ? (
                          <ApprovalImageCell row={row} onOpen={openImagePreview} />
                        ) : variant === "material" && isStatusColumn(column, key) && value !== "-" ? (
                          <span className="approval-material-status">{value}</span>
                        ) : (
                          renderApprovalCellContent(rawValue, column, key)
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="approval-drawer-empty">{section.emptyText ?? "暂无匹配结果"}</p>
      )}
      {section.truncated ? (
        <p className="approval-drawer-footnote">当前仅返回部分数据，完整数据以 ERP 为准。</p>
      ) : null}
      {imagePreview ? <ApprovalImagePreviewDialog preview={imagePreview} onClose={() => setImagePreview(null)} /> : null}
    </section>
  );
}

function ApprovalImageCell({
  onOpen,
  row,
}: {
  onOpen: (preview: Omit<ApprovalImagePreview, "url" | "loading" | "error" | "objectUrl">) => void;
  row: Record<string, unknown>;
}) {
  const status = approvalImageStatus(row);
  const sourceUrl = approvalImageSourceUrl(row);
  if (!sourceUrl || status === "无图" || status === "-") {
    return <>{status || "无图"}</>;
  }
  const isImage = approvalImageIsImage(row);
  return (
    <button
      className="design-upload-drawing-link"
      type="button"
      onClick={() =>
        onOpen({
          title: approvalImageTitle(row),
          sourceUrl,
          canEmbed: true,
          isImage,
          mimeType: approvalImageMimeType(row),
        })
      }
    >
      {status}
    </button>
  );
}

function ApprovalImagePreviewDialog({
  onClose,
  preview,
}: {
  onClose: () => void;
  preview: ApprovalImagePreview;
}) {
  return (
    <div className="design-upload-drawing-dialog-backdrop" role="presentation" onClick={onClose}>
      <section
        aria-label={preview.title}
        aria-modal="true"
        className="design-upload-drawing-dialog"
        role="dialog"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="design-upload-drawing-dialog__header">
          <div>
            <span>图片预览</span>
            <h3>{preview.title}</h3>
          </div>
          <div className="design-upload-drawing-dialog__actions">
            <a href={preview.url || preview.sourceUrl} target="_blank" rel="noreferrer">
              新窗口打开
            </a>
            <button aria-label="关闭图片预览" type="button" onClick={onClose}>
              ×
            </button>
          </div>
        </header>
        <div className="design-upload-drawing-dialog__body">
          {preview.loading ? (
            <div className="design-upload-drawing-dialog__fallback">
              <strong>正在加载图片</strong>
              <span>正在通过 Agent 代理读取 ERP 图片文件。</span>
            </div>
          ) : preview.canEmbed ? (
            preview.isImage ? (
              <img alt={preview.title} src={preview.url} />
            ) : (
              <iframe src={preview.url} title={preview.title} />
            )
          ) : (
            <div className="design-upload-drawing-dialog__fallback">
              <strong>当前图片不能直接在 Agent 弹窗内预览</strong>
              <span>{preview.error || "请使用右上角“新窗口打开”查看或下载原始文件。"}</span>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

function IdleDecisionCell({
  detail,
  onChanged,
  row,
  sessionId,
}: {
  detail: ApprovalDrawerDetail | null;
  onChanged: () => void;
  row: Record<string, unknown>;
  sessionId: string;
}) {
  const candidates = getRecordArray(row.scrapMatchCandidates ?? row.scrap_match_candidates);
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const closeTimerRef = useRef<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [popoverPosition, setPopoverPosition] = useState<{ left: number; top: number } | null>(null);
  const status = plainText(row.scrapDecisionStatus ?? row.scrap_decision_status, "");
  const label = plainText(
    row.scrapDecisionLabel ?? row.scrap_decision_label ?? row.scrapMatchSummary ?? row.scrap_match_summary,
    "",
  );
  const usedSummary = scrapUsedSummary(row, candidates);
  const canRelease = status === "active";
  const hasCandidate = candidates.length > 0;

  useEffect(() => {
    return () => {
      if (closeTimerRef.current) {
        window.clearTimeout(closeTimerRef.current);
      }
    };
  }, []);

  function clearPopoverCloseTimer() {
    if (closeTimerRef.current) {
      window.clearTimeout(closeTimerRef.current);
      closeTimerRef.current = null;
    }
  }

  function openPopover() {
    clearPopoverCloseTimer();
    const trigger = triggerRef.current;
    if (!trigger) {
      return;
    }
    const rect = trigger.getBoundingClientRect();
    const width = 360;
    const gap = 12;
    const viewportPadding = 8;
    const left = Math.max(viewportPadding, rect.left - width - gap);
    const top = Math.min(
      window.innerHeight - viewportPadding,
      Math.max(viewportPadding, rect.top + rect.height / 2),
    );
    setPopoverPosition({ left, top });
  }

  function scheduleClosePopover() {
    clearPopoverCloseTimer();
    closeTimerRef.current = window.setTimeout(() => {
      setPopoverPosition(null);
      closeTimerRef.current = null;
    }, 120);
  }

  async function saveDecision(decision: "use" | "partial" | "skip", selectedCandidate?: Record<string, unknown>) {
    if (busy) return;
    const payload: Record<string, unknown> = {
      decision,
      matchNote: "",
    };
    const candidate = selectedCandidate ?? candidates[0];
    if (decision !== "skip") {
      if (!candidate) {
        setError("没有可用闲置料候选。");
        return;
      }
      payload.scrapInventoryId = candidate.id;
      payload.matchNote = candidate.matchNote ?? "";
      const demandQuantity = getNumberLike(row.quantity) ?? 0;
      const availableQuantity = getNumberLike(candidate.availableQuantity) ?? 0;
      let usedQuantity = demandQuantity;
      if (decision === "partial") {
        const defaultQuantity = Math.min(
          getNumberLike(candidate.suggestedQuantity) ?? availableQuantity,
          demandQuantity || availableQuantity,
          availableQuantity || demandQuantity,
        );
        const value = window.prompt("请输入本次使用的闲置料数量", defaultQuantity > 0 ? String(defaultQuantity) : "");
        if (value === null) return;
        usedQuantity = Number(value);
        if (!Number.isFinite(usedQuantity) || usedQuantity <= 0) {
          setError("使用数量必须大于 0。");
          return;
        }
      } else if (availableQuantity > 0 && demandQuantity > 0 && availableQuantity < demandQuantity) {
        setError("闲置库存数量不足，不能完全使用。");
        return;
      }
      payload.usedQuantity = usedQuantity;
    } else if (!window.confirm("确认本明细不使用闲置料，继续正常下单？")) {
      return;
    }
    setPopoverPosition(null);
    await submitIdleAction(() => saveRowScrapDecision(sessionId, detail, row, payload));
  }

  async function releaseDecision() {
    if (busy || !window.confirm("确认释放当前明细占用的闲置料？")) return;
    await submitIdleAction(() => releaseRowScrapDecision(sessionId, detail, row));
  }

  async function submitIdleAction(action: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      await action();
      onChanged();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "闲置料操作失败。");
    } finally {
      setBusy(false);
    }
  }

  if (!hasCandidate && !canRelease && !label) {
    return <span>-</span>;
  }
  return (
    <div className="approval-idle-cell">
      {label && (!hasCandidate || canRelease) ? (
        <span className="approval-idle-label">
          <strong>{usedSummary || label}</strong>
        </span>
      ) : null}
      {hasCandidate && !canRelease ? (
        <div className="approval-idle-popover-wrap" onMouseLeave={scheduleClosePopover}>
          <button
            ref={triggerRef}
            className="approval-idle-trigger"
            disabled={busy}
            type="button"
            onFocus={openPopover}
            onMouseEnter={openPopover}
          >
            有可用闲置料
          </button>
          {popoverPosition && typeof document !== "undefined"
            ? createPortal(
                <div
                  className="approval-idle-popover approval-idle-popover--portal"
                  style={{ left: popoverPosition.left, top: popoverPosition.top }}
                  onMouseEnter={clearPopoverCloseTimer}
                  onMouseLeave={scheduleClosePopover}
                >
                  <div className="approval-idle-popover-summary">
                    {plainText(row.scrapMatchSummary ?? row.scrap_match_summary, "") ||
                      `有${candidates.length}条闲置料可匹配，请确认是否使用闲置料后再下单`}
                  </div>
                  {candidates.map((candidate) => (
                    <div
                      className="approval-idle-popover-item"
                      key={String(candidate.id ?? scrapCandidateLabel(candidate))}
                    >
                      <div className="approval-idle-popover-title">{scrapCandidateLabel(candidate)}</div>
                      <div className="approval-idle-popover-text">{scrapCandidateDetail(candidate)}</div>
                      <div className="approval-idle-popover-note">
                        {plainText(candidate.matchNote ?? candidate.match_note, "")}
                      </div>
                      <div className="approval-idle-popover-actions">
                        <button disabled={busy} type="button" onClick={() => saveDecision("use", candidate)}>
                          使用
                        </button>
                        <button disabled={busy} type="button" onClick={() => saveDecision("partial", candidate)}>
                          部分使用
                        </button>
                      </div>
                    </div>
                  ))}
                  <div className="approval-idle-popover-footer">
                    <button disabled={busy} type="button" onClick={() => saveDecision("skip")}>
                      不使用闲置料
                    </button>
                  </div>
                </div>,
                document.body,
              )
            : null}
        </div>
      ) : null}
      {canRelease ? (
        <button className="approval-idle-release" disabled={busy} type="button" onClick={releaseDecision}>
          释放
        </button>
      ) : null}
      {error ? <span className="approval-idle-error">{error}</span> : null}
    </div>
  );
}

function tableCellValue(row: Record<string, unknown>, key: string) {
  if (!key) {
    return undefined;
  }
  if (row[key] !== undefined) {
    return row[key];
  }
  const snakeKey = key.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);
  if (row[snakeKey] !== undefined) {
    return row[snakeKey];
  }
  if (key === "supplierName") {
    return row.supplier_name ?? row.supplier ?? row["供应商"];
  }
  return undefined;
}

function scrapCandidateLabel(candidate: Record<string, unknown>) {
  const no = plainText(candidate.scrapNo ?? candidate.scrap_no, "闲置料");
  const qty = renderCell(candidate.availableQuantity ?? candidate.available_quantity);
  return `${no} / 可用 ${qty}`;
}

function scrapCandidateDetail(candidate: Record<string, unknown>) {
  const materialNo = plainText(candidate.materialNo ?? candidate.material_no, "");
  const materialName = plainText(candidate.materialName ?? candidate.material_name, "");
  const materialMark = plainText(candidate.materialMark ?? candidate.material_mark, "");
  const specification = plainText(candidate.specification ?? candidate.spec, "");
  const size = plainText(candidate.size, "");
  const parts = [materialNo, materialName, materialMark, specification || size].filter(Boolean);
  return parts.length > 0 ? parts.join(" / ") : "-";
}

function scrapUsedSummary(row: Record<string, unknown>, candidates: Record<string, unknown>[]) {
  const status = plainText(row.scrapDecisionStatus ?? row.scrap_decision_status, "");
  if (status !== "active" && status !== "used") {
    return "";
  }
  const inventoryId = row.scrapInventoryId ?? row.scrap_inventory_id;
  const usedQuantity = renderCell(row.scrapReservedQuantity ?? row.scrap_reserved_quantity);
  const candidate =
    candidates.find((item) => String(item.id ?? item.scrapInventoryId ?? item.scrap_inventory_id) === String(inventoryId)) ??
    null;
  const rowNo = plainText(
    row.scrapInventoryNo ??
      row.scrap_inventory_no ??
      row.scrapNo ??
      row.scrap_no ??
      row.materialNo ??
      row.material_no,
    "",
  );
  const rowName = plainText(row.scrapInventoryName ?? row.scrap_inventory_name, "");
  const rowSpec = plainText(
    row.scrapInventorySpecification ??
      row.scrap_inventory_specification ??
      row.scrapInventorySpec ??
      row.scrap_inventory_spec,
    "",
  );
  const scrapNo =
    rowNo ||
    (candidate
      ? plainText(candidate.scrapNo ?? candidate.scrap_no ?? candidate.materialNo ?? candidate.material_no, "")
      : "");
  const scrapName =
    rowName || (candidate ? plainText(candidate.materialName ?? candidate.material_name, "") : "");
  const scrapSpec =
    rowSpec ||
    (candidate
      ? plainText(candidate.specification ?? candidate.spec ?? candidate.materialSpec ?? candidate.material_spec, "")
      : "");
  const parts = [
    scrapNo || (inventoryId !== null && inventoryId !== undefined && inventoryId !== "" ? `闲置料#${inventoryId}` : ""),
    scrapSpec,
    scrapName && scrapName !== scrapNo && scrapName !== scrapSpec ? scrapName : "",
    usedQuantity !== "-" ? `数量 ${usedQuantity}` : "",
  ].filter(Boolean);
  return parts.join(" · ");
}

function requestIdFromDetail(detail: ApprovalDrawerDetail | null) {
  const values = getRecord(detail?.interaction.values) ?? {};
  return values.requestId ?? values.businessId ?? values.designOrderId ?? values.orderId ?? values.id;
}

async function saveRowScrapDecision(
  sessionId: string,
  detail: ApprovalDrawerDetail | null,
  row: Record<string, unknown>,
  payload: Record<string, unknown>,
) {
  const isDraftItem = getBooleanLike(row.isDraftItem ?? row.is_draft_item) === true;
  if (isDraftItem) {
    const draftId = row.draftId ?? row.draft_id ?? requestIdFromDetail(detail);
    const seq = row.seq ?? row.rowIndex ?? row.row_index;
    if (draftId === null || draftId === undefined || seq === null || seq === undefined) {
      throw new Error("缺少草稿明细标识，不能保存闲置料决策。");
    }
    return saveDesignOrderDraftItemScrapDecision(sessionId, String(draftId), String(seq), payload);
  }
  const detailId = row.id ?? row.detailId ?? row.detail_id;
  if (detailId === null || detailId === undefined) {
    throw new Error("缺少明细 ID，不能保存闲置料决策。");
  }
  return saveDesignOrderItemScrapDecision(sessionId, String(detailId), payload);
}

async function releaseRowScrapDecision(
  sessionId: string,
  detail: ApprovalDrawerDetail | null,
  row: Record<string, unknown>,
) {
  const isDraftItem = getBooleanLike(row.isDraftItem ?? row.is_draft_item) === true;
  if (isDraftItem) {
    const draftId = row.draftId ?? row.draft_id ?? requestIdFromDetail(detail);
    const seq = row.seq ?? row.rowIndex ?? row.row_index;
    if (draftId === null || draftId === undefined || seq === null || seq === undefined) {
      throw new Error("缺少草稿明细标识，不能释放闲置料。");
    }
    return releaseDesignOrderDraftItemScrapDecision(sessionId, String(draftId), String(seq));
  }
  const detailId = row.id ?? row.detailId ?? row.detail_id;
  if (detailId === null || detailId === undefined) {
    throw new Error("缺少明细 ID，不能释放闲置料。");
  }
  return releaseDesignOrderItemScrapDecision(sessionId, String(detailId));
}

function workflowNodeTitle(row: Record<string, unknown>, index: number) {
  const raw = plainText(row.nodeName ?? row.name ?? row.title, "审批节点");
  if (index === 0 && ["提交", "发起"].includes(raw.trim())) {
    return "设计上传提交";
  }
  return raw;
}

function workflowNodeStatus(row: Record<string, unknown>) {
  const label = plainText(row.statusLabel, "").trim();
  if (label) {
    return label;
  }
  const raw = workflowNodeRawStatus(row);
  const labelMap: Record<string, string> = {
    approved: "已通过",
    completed: "已完成",
    done: "已完成",
    passed: "已通过",
    finished: "已完成",
    pending: "待审批",
    active: "待审批",
    current: "待审批",
    processing: "处理中",
    in_progress: "处理中",
    waiting: "待流转",
    wait: "待流转",
    not_started: "待流转",
    todo: "待流转",
    created: "待流转",
    rejected: "已驳回",
    reject: "已驳回",
    cancelled: "已取消",
    canceled: "已取消",
  };
  return labelMap[raw] ?? plainText(row.status ?? row.state, "待流转");
}

function workflowNodeRawStatus(row: Record<string, unknown>) {
  return plainText(row.status ?? row.state ?? row.nodeStatus ?? row.node_status, "").trim().toLowerCase();
}

function workflowNodeTone(row: Record<string, unknown>) {
  const raw = workflowNodeRawStatus(row);
  if (["approved", "completed", "done", "passed", "finished"].includes(raw)) {
    return "done";
  }
  if (["pending", "active", "current", "processing", "in_progress"].includes(raw)) {
    return "active";
  }
  if (["waiting", "wait", "not_started", "todo", "created"].includes(raw)) {
    return "waiting";
  }
  if (["rejected", "reject", "cancelled", "canceled", "error"].includes(raw)) {
    return "error";
  }
  const status = workflowNodeStatus(row);
  if (/已|通过|结束|完成/.test(status)) {
    return "done";
  }
  if (/待审批|处理中|当前/.test(status)) {
    return "active";
  }
  if (/待流转|未开始|等待/.test(status)) {
    return "waiting";
  }
  if (/驳回|拒绝|取消/.test(status)) {
    return "error";
  }
  return "waiting";
}

function workflowNodePeople(row: Record<string, unknown>) {
  const direct = plainText(row.approvers ?? row.actionUser ?? row.actionUserName ?? row.operator ?? row.userName, "");
  if (direct && direct !== "-") {
    return direct;
  }
  const users = [
    ...getRecordArray(row.pendingUsers),
    ...getRecordArray(row.approverUsers),
  ]
    .map((user) => plainText(user.nickName ?? user.nick_name ?? user.userName ?? user.user_name, ""))
    .filter(Boolean);
  return Array.from(new Set(users)).join("、");
}

function workflowAvatarText(people: string, status: string) {
  if (/超级管理员|管理员/.test(people)) {
    return "理";
  }
  if (people.includes("设计")) {
    return "主管";
  }
  if (people.includes("采购")) {
    return "主管";
  }
  if (/系统/.test(people)) {
    return "系";
  }
  return people.trim().slice(0, 2) || status.trim().slice(0, 2) || "审";
}

function workflowNodeComment(row: Record<string, unknown>) {
  return plainText(row.actionComment ?? row.comment ?? row.opinion, "");
}

function workflowNodeTime(row: Record<string, unknown>) {
  return formatApprovalTime(row.actionTime ?? row.updatedAt ?? row.createdAt ?? row.time);
}

function workflowAssigneeStatus(row: Record<string, unknown>, index: number, tone: string) {
  const title = workflowNodeTitle(row, index);
  if (isSubmitWorkflowRow(row, index)) {
    return "已提交";
  }
  if (title.includes("结束")) {
    return tone === "done" ? "已结束" : "待结束";
  }
  if (tone === "done") {
    return "已处理";
  }
  if (tone === "active") {
    return "待处理";
  }
  if (tone === "error") {
    return "已退回";
  }
  return "待流转";
}

function formatApprovalTime(value: unknown) {
  const raw = plainText(value, "").trim();
  if (!raw || raw === "-") {
    return "";
  }
  const normalized = raw.replace("T", " ").replace(/\.\d+$/, "");
  const match = normalized.match(/^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/);
  if (match) {
    return `${match[1]}-${match[2]}-${match[3]} ${match[4]}:${match[5]}`;
  }
  return normalized;
}

function approvalSubmitterName(detail: ApprovalDrawerDetail | null) {
  const values = getRecord(detail?.interaction.values) ?? {};
  const widgetRecord = getRecord(detail?.widget) ?? {};
  return plainText(
    values.submitterName ??
      values.applyUserName ??
      values.applicantName ??
      values.creatorName ??
      values.createBy ??
      values.createdBy ??
      widgetRecord.submitterName ??
      widgetRecord.applyUserName ??
      widgetRecord.creatorName,
    "超级管理员",
  );
}

function approvalSubmitTime(detail: ApprovalDrawerDetail | null, rows: Record<string, unknown>[]) {
  const values = getRecord(detail?.interaction.values) ?? {};
  return formatApprovalTime(
    values.submitTime ??
      values.createdAt ??
      values.createTime ??
      values.startedAt ??
      rows[0]?.actionTime ??
      rows[0]?.createdAt ??
      rows[0]?.time,
  );
}

function isSubmitWorkflowRow(row: Record<string, unknown>, index: number) {
  const title = workflowNodeTitle(row, index).trim();
  return title === "设计上传提交" || title === "提交" || title === "发起";
}

function approvalWorkflowRows(detail: ApprovalDrawerDetail | null, sections: MessageWidgetSection[]) {
  const rows = sections.flatMap((section) => section.rows ?? []);
  if (rows.length === 0 || isSubmitWorkflowRow(rows[0], 0)) {
    return rows;
  }
  return [
    {
      nodeName: "设计上传提交",
      statusLabel: "已通过",
      approvers: approvalSubmitterName(detail),
      actionComment: "设计上传提交",
      actionTime: approvalSubmitTime(detail, rows),
      syntheticSubmitNode: true,
    },
    ...rows,
  ];
}

function currentWorkflowRow(detail: ApprovalDrawerDetail | null, sections: MessageWidgetSection[]) {
  const rows = approvalWorkflowRows(detail, sections);
  return (
    rows.find((row, index) => !isSubmitWorkflowRow(row, index) && workflowNodeTone(row) === "active") ??
    rows.find((row, index) => !isSubmitWorkflowRow(row, index) && !/结束/.test(workflowNodeTitle(row, index))) ??
    rows[0] ??
    null
  );
}

function submitWorkflowRow(detail: ApprovalDrawerDetail | null, sections: MessageWidgetSection[]) {
  return approvalWorkflowRows(detail, sections)[0] ?? null;
}

function workflowContextButtonLabel(row: Record<string, unknown>, index: number, tone: string) {
  const title = workflowNodeTitle(row, index);
  if (isSubmitWorkflowRow(row, index)) {
    return "物料明细";
  }
  if (title.includes("采购") && (tone === "active" || tone === "done")) {
    return "采购明细";
  }
  return "";
}

function cleanApprovalTitle(value: string) {
  return value.replace(/^设计审批详情[：:]\s*/, "").replace(/^采购审批详情[：:]\s*/, "").trim();
}

function approvalBusinessLabel(detail: ApprovalDrawerDetail | null, selectedRow: ApprovalTodoRow | null) {
  const source = `${detail?.widget.title ?? ""} ${selectedRow?.title ?? ""}`;
  if (source.includes("采购")) {
    return "采购申请";
  }
  return "设计订单";
}

function approvalHeadline(detail: ApprovalDrawerDetail | null, selectedRow: ApprovalTodoRow | null) {
  const title = cleanApprovalTitle(selectedRow?.title ?? "");
  if (title) {
    return title;
  }
  return cleanApprovalTitle(detail?.widget.title ?? selectedRow?.requestNo ?? "审批详情");
}

function approvalStatusLabel(detail: ApprovalDrawerDetail | null, workflowSections: MessageWidgetSection[]) {
  const row = currentWorkflowRow(detail, workflowSections);
  const status = row ? workflowNodeStatus(row) : "";
  if (/待审批|处理中|待流转/.test(status)) {
    return "审批中";
  }
  if (/已|通过|完成|结束/.test(status)) {
    return "已通过";
  }
  if (/驳回|拒绝/.test(status)) {
    return "已驳回";
  }
  return "审批中";
}

function ApprovalDrawerSummary({
  detail,
  selectedRow,
  workflowSections,
}: {
  detail: ApprovalDrawerDetail | null;
  selectedRow: ApprovalTodoRow | null;
  workflowSections: MessageWidgetSection[];
}) {
  const currentRow = currentWorkflowRow(detail, workflowSections);
  const submitRow = submitWorkflowRow(detail, workflowSections);
  const requestNo = selectedRow?.requestNo ?? detail?.widget.subtitle ?? "-";
  const processName = cleanApprovalTitle(detail?.widget.title ?? selectedRow?.title ?? "-");
  const currentNode = currentRow ? workflowNodeTitle(currentRow, 0) : "-";
  const submitter = submitRow ? workflowNodePeople(submitRow) : "-";
  const submitTime = submitRow ? workflowNodeTime(submitRow) : "-";

  return (
    <>
      <section className="approval-detail-hero">
        <div>
          <span>{approvalBusinessLabel(detail, selectedRow)}</span>
          <h2>{approvalHeadline(detail, selectedRow)}</h2>
          <p>{requestNo}</p>
        </div>
        <strong data-status={approvalStatusLabel(detail, workflowSections)}>{approvalStatusLabel(detail, workflowSections)}</strong>
      </section>
      <section className="approval-detail-meta">
        <div>
          <span>流程名称</span>
          <strong>{processName || "-"}</strong>
        </div>
        <div>
          <span>当前节点</span>
          <strong>{currentNode}</strong>
        </div>
        <div>
          <span>发起人</span>
          <strong>{submitter && submitter !== "-" ? submitter : "超级管理员"}</strong>
        </div>
        <div>
          <span>发起时间</span>
          <strong>{submitTime && submitTime !== "-" ? submitTime : "-"}</strong>
        </div>
      </section>
    </>
  );
}

function ApprovalWorkflowTimeline({
  detail,
  materialSections,
  onOpenMaterial,
  sections,
}: {
  detail: ApprovalDrawerDetail | null;
  materialSections: MessageWidgetSection[];
  onOpenMaterial: (title: string) => void;
  sections: MessageWidgetSection[];
}) {
  const rows = approvalWorkflowRows(detail, sections);
  if (rows.length === 0) {
    return <p className="approval-drawer-empty">正在读取审批流程，或系统暂未返回 workflow progress。</p>;
  }
  return (
    <div className="approval-workflow-timeline">
      {rows.map((row, index) => {
        const status = workflowNodeStatus(row);
        const tone = workflowNodeTone(row);
        const people = workflowNodePeople(row);
        const comment = workflowNodeComment(row);
        const time = workflowNodeTime(row);
        const contextButtonLabel = workflowContextButtonLabel(row, index, tone);
        const canOpenMaterial = Boolean(contextButtonLabel) && materialSections.length > 0;
        const assigneeStatus = workflowAssigneeStatus(row, index, tone);
        return (
          <div className="approval-workflow-node" data-tone={tone} key={`workflow-node-${rowIdentity(row, index)}`}>
            <span className="approval-workflow-dot" />
            <div className="approval-workflow-card">
              <div className="approval-workflow-card-head">
                <div>
                  <strong>{workflowNodeTitle(row, index)}</strong>
                  <span>{status}</span>
                </div>
                <div className="approval-workflow-card-side">
                  {time && time !== "-" ? <time>{time}</time> : null}
                </div>
              </div>
              {people && people !== "-" ? (
                <div className="approval-workflow-people">
                  <span className="approval-workflow-avatar">{workflowAvatarText(people, status)}</span>
                  <div>
                    <strong>{people}</strong>
                    <em>{assigneeStatus}</em>
                  </div>
                  {canOpenMaterial ? (
                    <button
                      className="approval-workflow-material-link"
                      type="button"
                      onClick={() => onOpenMaterial(contextButtonLabel)}
                    >
                      <FileSearch size={14} />
                      {contextButtonLabel}
                    </button>
                  ) : null}
                </div>
              ) : null}
              {comment && comment !== "-" ? (
                <p className="approval-workflow-comment">
                  <span>意见</span>
                  {comment}
                </p>
              ) : null}
            </div>
          </div>
        );
      })}
    </div>
  );
}

function ApprovalDrawerStats({ detail }: { detail: ApprovalDrawerDetail | null }) {
  const stats = detail?.widget.stats ?? [];
  if (!detail || stats.length === 0) {
    return null;
  }
  return (
    <div className="approval-drawer-stats">
      {stats.map((stat, index) => (
        <div key={`${stat.label ?? "stat"}-${index}`}>
          <span>{stat.label ?? "字段"}</span>
          <strong>{stat.value ?? "-"}</strong>
        </div>
      ))}
    </div>
  );
}

function ApprovalDrawerActionBar({
  busy,
  detail,
  state,
  onAction,
}: {
  busy: boolean;
  detail: ApprovalDrawerDetail | null;
  state?: InteractionState;
  onAction: (submission: InteractionSubmission) => void;
}) {
  const interaction = detail?.interaction;
  const interactionId = interaction?.id ?? "";
  const [comment, setComment] = useState("");
  const [validationError, setValidationError] = useState("");
  const submitted = state?.submitted === true;
  const submitting = state?.submitting === true;
  const rejectSupported =
    detail?.widget.type === "procurement.purchase_manager_approval.detail" ||
    detail?.interaction.values?.rejectSupported === true;
  const disabled = !interaction || submitted || submitting;

  useEffect(() => {
    setComment("");
    setValidationError("");
  }, [interactionId]);

  function submit(action: "approve" | "reject") {
    if (!interaction || disabled || (action === "reject" && !rejectSupported)) {
      return;
    }
    const normalizedComment = comment.trim();
    if (action === "reject" && !normalizedComment) {
      setValidationError("驳回必须填写明确原因。");
      return;
    }
    setValidationError("");
    onAction({
      interaction,
      value: null,
      values: {
        ...(interaction.values ?? {}),
        action,
        comment: normalizedComment || "同意",
      },
      option: null,
    });
    setComment("");
  }

  return (
    <footer className="approval-drawer-actions">
      <label className="approval-drawer-comment">
        <span>审批意见</span>
        <textarea
          aria-invalid={validationError ? "true" : undefined}
          disabled={disabled}
          maxLength={300}
          placeholder="填写审批意见，提交后同步到审批记录"
          value={comment}
          onChange={(event) => {
            setComment(event.target.value);
            if (validationError) {
              setValidationError("");
            }
          }}
        />
        {validationError ? <em className="approval-drawer-comment-error">{validationError}</em> : null}
      </label>
      <div className="approval-drawer-action-buttons">
        {!rejectSupported ? <span>当前接口未提供驳回能力</span> : null}
        <button
          className="approval-drawer-reject"
          disabled={disabled || !rejectSupported}
          type="button"
          onClick={() => submit("reject")}
        >
          <XCircle size={16} />
          驳回
        </button>
        <button className="approval-drawer-approve" disabled={disabled} type="button" onClick={() => submit("approve")}>
          <CheckCircle2 size={16} />
          {submitted ? "已提交" : submitting ? "提交中..." : "通过"}
        </button>
      </div>
    </footer>
  );
}

function purchaseContextSummary(detail: ApprovalDrawerDetail | null, sections: MessageWidgetSection[]) {
  const values = getRecord(detail?.interaction.values) ?? {};
  const workflowSections = approvalWorkflowSections(detail);
  const currentRow = currentWorkflowRow(detail, workflowSections);
  const rows = sections.flatMap((section) => section.rows ?? []);
  const totalQuantity = rows.reduce((sum, row) => sum + (getNumberLike(tableCellValue(row, "quantity")) ?? 0), 0);
  const summaryRows: Array<[string, unknown]> = [
    ["申请单号", values.requestNo ?? detail?.widget.subtitle ?? "-"],
    ["申请标题", approvalHeadline(detail, null)],
    ["申请人", approvalSubmitterName(detail)],
    ["申请部门", values.departmentName ?? values.deptName ?? "-"],
    ["预估金额", values.estimatedAmount ?? values.estimateAmount ?? "0"],
    ["期望到货日期", values.expectedDate ?? values.expectArrivalDate ?? "-"],
    ["业务类型", values.businessType ?? "-"],
    ["加急状态", values.urgencyLevel ?? values.urgentLevel ?? "normal"],
    ["总数量", totalQuantity || rows.length || "-"],
    ["当前节点", currentRow ? workflowNodeTitle(currentRow, 0) : "-"],
    ["审批状态", approvalStatusLabel(detail, workflowSections)],
    ["备注", values.remark ?? values.comment ?? "-"],
  ];
  return summaryRows;
}

function ApprovalPurchaseContextSummary({
  detail,
  sections,
}: {
  detail: ApprovalDrawerDetail | null;
  sections: MessageWidgetSection[];
}) {
  const rows = purchaseContextSummary(detail, sections);
  return (
    <section className="approval-purchase-summary">
      {rows.map(([label, value]) => (
        <div key={label}>
          <span>{label}</span>
          <strong>{renderCell(value)}</strong>
        </div>
      ))}
    </section>
  );
}

function ApprovalMaterialDetailDialog({
  detail,
  onClose,
  onRefreshDetail,
  open,
  sections,
  sessionId,
  title,
}: {
  detail: ApprovalDrawerDetail | null;
  onClose: () => void;
  onRefreshDetail: () => void;
  open: boolean;
  sections: MessageWidgetSection[];
  sessionId: string;
  title: string;
}) {
  if (!open) {
    return null;
  }
  const isPurchaseContext = isPurchaseContextTitle(title);
  const displaySections = isPurchaseContext ? purchaseApprovalSections(sections) : sections;
  return (
    <div aria-label="物料明细" aria-modal="true" className="approval-material-dialog" role="dialog">
      <div className="approval-material-dialog-backdrop" onClick={onClose} />
      <section className="approval-material-dialog-panel">
        <header className="approval-material-dialog-header">
          <div>
            <span>审批上下文</span>
            <h3>{title || "物料明细"}</h3>
            <p>{detail?.widget.subtitle ?? detail?.widget.title ?? "设计上传提交明细"}</p>
          </div>
          <button aria-label={`关闭${title || "物料明细"}`} type="button" onClick={onClose}>
            <X size={18} />
          </button>
        </header>
        <div className="approval-material-dialog-body">
          {isPurchaseContext ? <ApprovalPurchaseContextSummary detail={detail} sections={displaySections} /> : null}
          {displaySections.length > 0 ? (
            displaySections.map((section, index) => (
              <ApprovalSectionTable
                detail={detail}
                key={sectionKey(section, index)}
                section={section}
                sessionId={sessionId}
                onRefreshDetail={onRefreshDetail}
                variant="material"
              />
            ))
          ) : (
            <p className="approval-drawer-empty">暂无{title || "物料明细"}。</p>
          )}
        </div>
      </section>
    </div>
  );
}

export function ApprovalToolDrawer({
  actionState,
  busy,
  detail,
  drawerError,
  inbox,
  open,
  sessionId,
  selectedRow,
  onAction,
  onClose,
  onRefresh,
  onSelect,
}: {
  actionState?: InteractionState;
  busy: boolean;
  detail: ApprovalDrawerDetail | null;
  drawerError?: string;
  inbox: ApprovalInbox | null;
  open: boolean;
  sessionId: string;
  selectedRow: ApprovalTodoRow | null;
  onAction: (submission: InteractionSubmission) => void;
  onClose: () => void;
  onRefresh: () => void;
  onSelect: (row: ApprovalTodoRow) => void;
}) {
  const workflowSections = approvalWorkflowSections(detail);
  const materialSections = approvalMaterialSections(detail);
  const [materialDialogOpen, setMaterialDialogOpen] = useState(false);
  const [materialDialogTitle, setMaterialDialogTitle] = useState("物料明细");
  const refreshSelectedDetail = () => {
    if (selectedRow) {
      onSelect(selectedRow);
    } else {
      onRefresh();
    }
  };

  if (!open) {
    return null;
  }

  return (
    <aside aria-label="审批工具抽屉" className="approval-tool-drawer">
      <div className="approval-tool-drawer-backdrop" onClick={onClose} />
      <section className="approval-tool-panel">
        <header className="approval-tool-header">
          <div>
            <h1>审批详情</h1>
          </div>
          <button aria-label="关闭审批工具" type="button" onClick={onClose}>
            <X size={18} />
          </button>
        </header>

        <ApprovalDrawerSummary detail={detail} selectedRow={selectedRow} workflowSections={workflowSections} />
        {drawerError ? <div className="approval-tool-error">{drawerError}</div> : null}

        <div className="approval-tool-body">
          <section className="approval-tool-section">
            <div className="approval-tool-section-title">
              <strong>审批流程</strong>
            </div>
            {workflowSections.length > 0 ? (
              <ApprovalWorkflowTimeline
                detail={detail}
                materialSections={materialSections}
                sections={workflowSections}
                onOpenMaterial={(title) => {
                  setMaterialDialogTitle(title || "物料明细");
                  setMaterialDialogOpen(true);
                }}
              />
            ) : (
              <p className="approval-drawer-empty">正在读取审批流程，或系统暂未返回 workflow progress。</p>
            )}
          </section>
          <section className="approval-tool-section approval-record-section">
            <div className="approval-tool-section-title">
              <strong>审批记录</strong>
            </div>
          </section>
        </div>

        <ApprovalDrawerActionBar
          busy={busy}
          detail={detail}
          state={actionState}
          onAction={onAction}
        />
        <ApprovalMaterialDetailDialog
          detail={detail}
          open={materialDialogOpen}
          sections={materialSections}
          sessionId={sessionId}
          title={materialDialogTitle}
          onClose={() => setMaterialDialogOpen(false)}
          onRefreshDetail={refreshSelectedDetail}
        />
      </section>
    </aside>
  );
}
