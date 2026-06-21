"use client";

import { withEmbeddedErpParams } from "@/lib/auth";
import { normalizeRoleResidentKey } from "@/lib/roleProfiles";

export type RoleResidentSearchParams = {
  get: (name: string) => string | null;
};

export type RoleResidentEntry = {
  key: string;
  label: string;
  title: string;
};

export const ROLE_RESIDENT_QUERY_PARAM_KEYS = [
  "roleResident",
  "aiRole",
  "roleKey",
  "roleLabel",
  "roleTitle",
] as const;

const EMBEDDED_QUERY_PARAM_KEYS = ["embedded", "handoff", "erpHandoff"] as const;
const EMPTY_PAUSED_ROLE_RESIDENT_KEYS = new Set<string>();

const ROLE_RESIDENT_LABELS: Record<string, string> = {
  buyer: "采购人员",
  purchase_user: "采购人员",
  purchase_manager: "采购主管",
  outsource_manager: "委外主管",
  "outsource-manager": "委外主管",
  outsource_supervisor: "委外主管",
  production_outsource_manager: "委外主管",
  production_planner: "排产人员",
  design_user: "设计人员",
  design_approver: "设计主管",
  design_manager: "设计主管",
  warehouse: "仓库人员",
  warehouse_user: "仓库人员",
  "warehouse-user": "仓库人员",
  supplier: "供应商",
  processor: "加工方",
  quality: "品质人员",
  quality_user: "品质人员",
  production_user: "排产人员",
};

function queryText(value: string | null) {
  const trimmed = value?.trim();
  return trimmed ? trimmed : "";
}

function browserOrigin() {
  return typeof window === "undefined" ? "http://localhost" : window.location.origin;
}

function getRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

export function roleResidentLabel(roleKey: string) {
  const normalized = normalizeRoleResidentKey(roleKey);
  return ROLE_RESIDENT_LABELS[normalized] ?? (normalized || roleKey);
}

export function isRoleResidentKeyPaused(
  roleKey: string,
  pausedKeys: ReadonlySet<string> = EMPTY_PAUSED_ROLE_RESIDENT_KEYS,
) {
  const normalized = normalizeRoleResidentKey(roleKey);
  return Boolean(normalized && pausedKeys.has(normalized));
}

export function readRoleResidentKeyFromSearchParams(searchParams: RoleResidentSearchParams) {
  return normalizeRoleResidentKey(
    searchParams.get("roleResident") ?? searchParams.get("aiRole") ?? searchParams.get("roleKey"),
  );
}

export function readRoleResidentKeyFromWindow() {
  if (typeof window === "undefined") {
    return "";
  }
  return readRoleResidentKeyFromSearchParams(new URLSearchParams(window.location.search));
}

export function readRoleResidentEntryFromSearchParams(
  searchParams: RoleResidentSearchParams,
  {
    defaultTitleSuffix = "常驻会话",
    pausedKeys = EMPTY_PAUSED_ROLE_RESIDENT_KEYS,
  }: {
    defaultTitleSuffix?: string;
    pausedKeys?: ReadonlySet<string>;
  } = {},
): RoleResidentEntry | null {
  const key = readRoleResidentKeyFromSearchParams(searchParams);
  if (!key || isRoleResidentKeyPaused(key, pausedKeys)) {
    return null;
  }
  const label = queryText(searchParams.get("roleLabel") ?? searchParams.get("label")) || roleResidentLabel(key);
  const title = queryText(searchParams.get("roleTitle") ?? searchParams.get("title")) || `${label}${defaultTitleSuffix}`;
  return { key, label, title };
}

export function readRoleResidentEntryFromWindow(options?: Parameters<typeof readRoleResidentEntryFromSearchParams>[1]) {
  if (typeof window === "undefined") {
    return null;
  }
  return readRoleResidentEntryFromSearchParams(new URLSearchParams(window.location.search), options);
}

function pathWithRoleResidentParams(
  path: string,
  role: { key: string; label?: string | null; title?: string | null },
  extraParams?: Record<string, string | null | undefined>,
) {
  const url = new URL(withEmbeddedErpParams(path), browserOrigin());
  const roleKey = normalizeRoleResidentKey(role.key);
  if (roleKey) {
    url.searchParams.set("roleResident", roleKey);
  }
  const label = queryText(role.label ?? null);
  if (label) {
    url.searchParams.set("roleLabel", label);
  }
  const title = queryText(role.title ?? null);
  if (title) {
    url.searchParams.set("roleTitle", title);
  }
  for (const [key, value] of Object.entries(extraParams ?? {})) {
    const text = queryText(value ?? null);
    if (text) {
      url.searchParams.set(key, text);
    }
  }
  return `${url.pathname}${url.search}${url.hash}`;
}

export function roleResidentSessionPath(
  sessionId: string,
  role: { key: string; label?: string | null; title?: string | null },
) {
  return pathWithRoleResidentParams(`/session/${sessionId}`, role);
}

export function roleResidentTodoPath(
  role: { key: string; label?: string | null; title?: string | null },
  supplierOrderId?: string | null,
) {
  return pathWithRoleResidentParams("/todo", role, { supplierOrderId });
}

export function decoratePathWithRoleResidentSearchParams(
  path: string,
  searchParams: RoleResidentSearchParams,
) {
  const url = new URL(path, "http://localhost");
  for (const key of [...EMBEDDED_QUERY_PARAM_KEYS, ...ROLE_RESIDENT_QUERY_PARAM_KEYS]) {
    const value = searchParams.get(key);
    if (value && !url.searchParams.has(key)) {
      url.searchParams.set(key, value);
    }
  }
  return `${url.pathname}${url.search}${url.hash}`;
}

export function sessionHrefWithRoleResident(
  session: { sessionId: string; roleResidentKey?: string | null },
  decoratePath: (path: string) => string,
) {
  return pathWithRoleResidentParams(decoratePath(`/session/${session.sessionId}`), {
    key: session.roleResidentKey ?? "",
  });
}

export function sessionBoundRoleResidentKey(state: Record<string, unknown>) {
  const activeRole = getRecord(state.activeRole);
  return (
    normalizeRoleResidentKey(state.roleResidentKey) ||
    normalizeRoleResidentKey(state.roleContextKey) ||
    normalizeRoleResidentKey(state.agent_profile) ||
    normalizeRoleResidentKey(activeRole?.key)
  );
}
