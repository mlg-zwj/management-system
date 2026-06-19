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

export function normalizedPurchaseWorkbenchRoleKey(value: unknown) {
  return typeof value === "string" ? value.trim().toLowerCase().replace(/[^a-z0-9_-]/g, "") : "";
}

export function isPurchaseWorkbenchRole(roleKey: unknown) {
  return BUYER_WORKBENCH_ROLE_KEYS.has(normalizedPurchaseWorkbenchRoleKey(roleKey));
}

export function canUsePurchaseWorkbench(
  roleKey: unknown,
  capability: { buyerTasks?: boolean },
  approvalProfile: string | null | undefined,
) {
  return Boolean(
    capability.buyerTasks ||
      approvalProfile === "purchase_manager" ||
      isPurchaseWorkbenchRole(roleKey),
  );
}

export function purchaseWorkbenchRoleKeyFromSessionState(
  state: Record<string, unknown> | undefined,
) {
  if (!state) {
    return "";
  }
  const activeRole =
    state.activeRole && typeof state.activeRole === "object" && !Array.isArray(state.activeRole)
      ? (state.activeRole as Record<string, unknown>)
      : {};
  return (
    normalizedPurchaseWorkbenchRoleKey(state.roleResidentKey) ||
    normalizedPurchaseWorkbenchRoleKey(state.roleContextKey) ||
    normalizedPurchaseWorkbenchRoleKey(state.agent_profile) ||
    normalizedPurchaseWorkbenchRoleKey(activeRole.key)
  );
}

export function shouldOpenPurchaseWorkbenchForSessionState(
  state: Record<string, unknown> | undefined,
) {
  const sessionKind = typeof state?.sessionKind === "string" ? state.sessionKind : "";
  return sessionKind.endsWith("_resident") && isPurchaseWorkbenchRole(
    purchaseWorkbenchRoleKeyFromSessionState(state),
  );
}
