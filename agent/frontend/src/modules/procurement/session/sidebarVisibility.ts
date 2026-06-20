import type { SidebarSessionVisibilityInput } from "@/platform/sessions/sidebarVisibility";
import { isPurchaseWorkbenchRole } from "@/modules/procurement/workbench/access";

export function isProcurementSidebarSessionVisibleForRole(
  session: SidebarSessionVisibilityInput,
  roleResidentKey: string,
) {
  const sessionRole = session.roleResidentKey ?? "";
  return (
    session.conversationKind === "supplier_order" &&
    isPurchaseWorkbenchRole(roleResidentKey) &&
    isPurchaseWorkbenchRole(sessionRole)
  );
}
