import type { DesignUploadSheetType } from "@/lib/api";

export const DESIGN_UPLOAD_SHEET_TYPES: Array<{ value: DesignUploadSheetType; label: string }> = [
  { value: "hardware", label: "五金" },
  { value: "steel", label: "钢料" },
  { value: "mold_repair", label: "修模改模" },
];

export function designUploadSheetTypeLabel(value: DesignUploadSheetType) {
  return DESIGN_UPLOAD_SHEET_TYPES.find((item) => item.value === value)?.label ?? "五金";
}

export function designUploadFileKindLabel(value: DesignUploadSheetType) {
  return value === "mold_repair" ? "图纸" : "料单";
}

export function designUploadActionLabel(value: DesignUploadSheetType) {
  return `上传${designUploadSheetTypeLabel(value)}${designUploadFileKindLabel(value)}`;
}

export function designUploadAccept(value: DesignUploadSheetType) {
  return value === "mold_repair" ? ".dxf" : ".xls,.xlsx,.csv";
}

export function designUploadSheetTypeForFile(file: File | null, fallback: DesignUploadSheetType) {
  return file?.name.toLowerCase().endsWith(".dxf") ? "mold_repair" : fallback;
}

export function isMissingSessionError(error: unknown) {
  return error instanceof Error && error.message.includes("当前会话在后端不存在");
}

export function replaceSessionIdInCurrentUrl(sessionId: string) {
  if (typeof window === "undefined") {
    return `/session/${sessionId}`;
  }
  const url = new URL(window.location.href);
  url.pathname = `/session/${sessionId}`;
  return `${url.pathname}${url.search}${url.hash}`;
}

export function localMessageId(role: "assistant" | "user") {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `${role}:local:${crypto.randomUUID()}`;
  }
  return `${role}:local:${Date.now()}:${Math.random().toString(36).slice(2)}`;
}

export function getString(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

export function getNumberLike(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim()) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

export function getBoolean(value: unknown): boolean | null {
  return typeof value === "boolean" ? value : null;
}

export function getBooleanLike(value: unknown): boolean | null {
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

export function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

export function getRecordArray(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.filter((item): item is Record<string, unknown> => Boolean(getRecord(item)))
    : [];
}

export function readStoredPartProcessingPrompt(sessionId: string): string | null {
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

export function writeStoredPartProcessingPrompt(sessionId: string, partNo: string | null) {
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

export function readStoredMoldOutsourcePrompt(sessionId: string) {
  if (typeof window === "undefined") {
    return false;
  }
  try {
    return window.localStorage.getItem(moldOutsourcePromptStorageKey(sessionId)) === "1";
  } catch {
    return false;
  }
}

export function writeStoredMoldOutsourcePrompt(sessionId: string, pending: boolean) {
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

export function schedulingIdempotencyKey(actionType: string, values: Record<string, unknown>) {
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

export const CONVERSATION_FOCUS_ACTION = "agent.conversation.focus";

export function formatDateOnly(value: unknown) {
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

export function compactDisplayText(value: unknown): string | null {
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

export function firstCompactText(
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

export function firstPositiveNumber(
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

export function firstStrictPositiveNumber(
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

export function sumFirstNumberByRow(rows: Record<string, unknown>[], keys: string[]) {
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

function partProcessingPromptStorageKey(sessionId: string) {
  return `agent:part-processing-prompt:${sessionId}`;
}

function moldOutsourcePromptStorageKey(sessionId: string) {
  return `agent:mold-outsource-prompt:${sessionId}`;
}
