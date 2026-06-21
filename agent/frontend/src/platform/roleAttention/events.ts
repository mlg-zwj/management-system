export const ROLE_ATTENTION_REFRESH_EVENT = "agent-role-attention-refresh";

export type RoleAttentionRefreshDetail = {
  roleKey?: string | null;
  sourceId?: string | null;
};

export function notifyRoleAttentionChanged(detail: RoleAttentionRefreshDetail = {}): void {
  if (typeof window === "undefined") {
    return;
  }
  window.dispatchEvent(new CustomEvent<RoleAttentionRefreshDetail>(ROLE_ATTENTION_REFRESH_EVENT, { detail }));
}

export function notifyRoleAttentionChangedSafely(detail: RoleAttentionRefreshDetail = {}): void {
  try {
    notifyRoleAttentionChanged(detail);
  } catch {
    return;
  }
}
