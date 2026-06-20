import {
  registerSidebarSessionVisibilityExtension,
  type SidebarSessionVisibilityInput,
} from "@/platform/sessions/sidebarVisibility";
import { isPurchaseWorkbenchRole } from "@/modules/procurement/workbench/access";

let registered = false;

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

export function registerProcurementSidebarSessionVisibility() {
  if (registered) {
    return;
  }
  registerSidebarSessionVisibilityExtension(isProcurementSidebarSessionVisibleForRole);
  registered = true;
}
