const TRACE_ROLES = new Set([
  "design_user",
  "design_manager",
  "design_approver",
  "purchase_user",
  "purchase_manager",
  "supplier",
  "warehouse_user",
]);

const DESIGN_USER_ROLE_ALIASES = new Set([
  "designer",
  "design_staff",
  "entrust_designer",
  "entrust_design_user",
]);
const DESIGN_MANAGER_ROLE_ALIASES = new Set([
  "design_supervisor",
  "design_approver",
  "entrust_design_approver",
  "entrust_design_manager",
]);
const PURCHASE_USER_ROLE_ALIASES = new Set([
  "buyer",
  "purchase",
  "purchaser",
  "purchase_staff",
  "entrust_purchaser",
]);
const PURCHASE_MANAGER_ROLE_ALIASES = new Set([
  "purchase_supervisor",
  "procurement_manager",
  "entrust_purchase_manager",
]);
const SUPPLIER_ROLE_ALIASES = new Set([
  "vendor",
  "supplier_user",
  "supplier_manager",
  "entrust_supplier",
  "entrust_supplier_user",
]);
const WAREHOUSE_ROLE_ALIASES = new Set(["warehouse", "warehouse_staff"]);

export function isProcurementTraceRole(roleKey: string | null | undefined) {
  return TRACE_ROLES.has(normalizeProcurementTraceRoleKey(roleKey));
}

export function normalizeProcurementTraceRoleKey(roleKey: string | null | undefined) {
  const value = String(roleKey || "").trim().toLowerCase();
  if (DESIGN_USER_ROLE_ALIASES.has(value)) return "design_user";
  if (DESIGN_MANAGER_ROLE_ALIASES.has(value)) return "design_manager";
  if (PURCHASE_USER_ROLE_ALIASES.has(value)) return "purchase_user";
  if (PURCHASE_MANAGER_ROLE_ALIASES.has(value)) return "purchase_manager";
  if (SUPPLIER_ROLE_ALIASES.has(value)) return "supplier";
  if (WAREHOUSE_ROLE_ALIASES.has(value)) return "warehouse_user";
  return value;
}
