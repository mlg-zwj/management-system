const TRACE_ROLES = new Set([
  "design_user",
  "design_manager",
  "design_approver",
  "purchase_user",
  "purchase_manager",
  "supplier",
  "warehouse_user",
]);

export function isProcurementTraceRole(roleKey: string | null | undefined) {
  return TRACE_ROLES.has(normalizeProcurementTraceRoleKey(roleKey));
}

export function normalizeProcurementTraceRoleKey(roleKey: string | null | undefined) {
  const value = String(roleKey || "").trim().toLowerCase();
  if (["designer", "design_staff", "entrust_design_user"].includes(value)) return "design_user";
  if (["design_supervisor", "design_approver", "entrust_design_manager"].includes(value)) return "design_manager";
  if (["buyer", "purchase", "purchaser", "purchase_staff"].includes(value)) return "purchase_user";
  if (value === "vendor") return "supplier";
  if (["warehouse", "warehouse_staff"].includes(value)) return "warehouse_user";
  return value;
}
