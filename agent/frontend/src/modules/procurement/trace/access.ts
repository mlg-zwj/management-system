const TRACE_ROLES = new Set([
  "design_user",
  "design_manager",
  "purchase_user",
  "purchase_manager",
  "supplier",
  "warehouse_user",
]);

export function isProcurementTraceRole(roleKey: string | null | undefined) {
  return TRACE_ROLES.has(normalizeProcurementTraceRoleKey(roleKey));
}

export function normalizeProcurementTraceRoleKey(roleKey: string | null | undefined) {
  return String(roleKey || "").trim().toLowerCase();
}
