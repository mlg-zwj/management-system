import type { AgentTask, AgentTaskStatus } from "@/lib/api";

export type TaskRecord = Record<string, unknown>;

export const TASK_STATUS_LABELS: Record<AgentTaskStatus, string> = {
  pending: "待处理",
  in_progress: "进行中",
  waiting_external: "外部等待",
  approved: "已通过",
  rejected: "已拒绝",
  done: "已完成",
  cancelled: "已取消",
};

export function recordFrom(value: unknown): TaskRecord {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as TaskRecord) : {};
}

export function recordsFrom(value: unknown): TaskRecord[] {
  return Array.isArray(value) ? value.filter((item): item is TaskRecord => Boolean(item) && typeof item === "object" && !Array.isArray(item)) : [];
}

export function stringFrom(value: unknown): string {
  if (value === null || value === undefined) {
    return "";
  }
  return String(value).trim();
}

export function displayValue(value: unknown, fallback = "-"): string {
  const text = stringFrom(value);
  return text || fallback;
}

export function firstString(...values: unknown[]): string {
  for (const value of values) {
    const text = stringFrom(value);
    if (text) {
      return text;
    }
  }
  return "";
}

export function boolFrom(value: unknown): boolean {
  if (typeof value === "boolean") {
    return value;
  }
  const normalized = stringFrom(value).toLowerCase();
  return ["1", "true", "yes", "y", "是"].includes(normalized);
}

export function formatTaskDateTime(value: unknown): string {
  const raw = stringFrom(value);
  if (!raw) {
    return "";
  }
  const date = new Date(raw);
  if (Number.isNaN(date.getTime())) {
    return raw;
  }
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
}

export function taskLifecycle(task: AgentTask): TaskRecord {
  return recordFrom(task.payload.lifecycle);
}

export function taskStageLabel(task: AgentTask): string {
  const lifecycle = taskLifecycle(task);
  return firstString(lifecycle.stageLabel, lifecycle.statusLabel, TASK_STATUS_LABELS[task.status]);
}

export function taskAssigneeLabel(task: AgentTask): string {
  if (task.assignee_partner_id) {
    return `伙伴 ${task.assignee_partner_id}`;
  }
  if (task.assignee_user_id) {
    return `用户 ${task.assignee_user_id}`;
  }
  return task.role_key;
}

export function taskSourceLabel(task: AgentTask): string {
  return task.source_biz_type ?? task.source_system;
}

export function compactNumber(value: unknown): string {
  const text = stringFrom(value);
  if (!text) {
    return "";
  }
  const numeric = Number(text);
  if (!Number.isFinite(numeric)) {
    return text;
  }
  return Number.isInteger(numeric) ? String(numeric) : String(Number(numeric.toFixed(3)));
}
