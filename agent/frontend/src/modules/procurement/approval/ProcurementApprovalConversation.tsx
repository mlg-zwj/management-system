"use client";

import { RefreshCw } from "lucide-react";
import type { InteractionRequest, MessageWidget } from "@/components/AiRichMessage";

export type ApprovalProfile = "design_manager" | "purchase_manager";

export type ApprovalTodoRow = {
  requestId: string;
  requestNo: string;
  title: string;
  taskId?: string;
  sourceMode?: string;
};

export type ApprovalInbox = {
  profile: ApprovalProfile;
  label: string;
  rows: ApprovalTodoRow[];
  total: number;
  updatedAt?: string | null;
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
  return profile === "purchase_manager" ? "purchase_manager_approval" : "design_order_transfer";
}

export function approvalProfileLabel(profile: ApprovalProfile) {
  return profile === "purchase_manager" ? "采购主管审批" : "设计主管审批";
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
        taskId:
          row.taskId === null || row.taskId === undefined || row.taskId === ""
            ? undefined
            : String(row.taskId),
        sourceMode:
          typeof row.sourceMode === "string" && row.sourceMode.trim()
            ? row.sourceMode
            : undefined,
      },
    ];
  });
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
    taskId: row.taskId,
    sourceMode: row.sourceMode,
  };
}

function isApprovalDetailWidget(widget: MessageWidget) {
  return (
    widget.type === "procurement.design_manager_approval.detail" ||
    widget.type === "procurement.purchase_manager_approval.detail"
  );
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
      /^当前没有待处理的(设计主管|采购主管)审批待办。?$/.test(content))
  );
}

function isApprovalDetailMessage(message: ApprovalMessageLike) {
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
  onRefresh,
}: {
  inbox: ApprovalInbox;
  busy: boolean;
  onOpen: (row: ApprovalTodoRow) => void;
  onRefresh: () => void;
}) {
  return (
    <section className="approval-current-panel" id="todo-approval-inbox">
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
