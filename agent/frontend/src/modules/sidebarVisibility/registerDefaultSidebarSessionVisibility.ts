"use client";

import { registerProcurementSidebarSessionVisibility } from "@/modules/procurement/session/sidebarVisibility";

let registered = false;

const DEFAULT_SIDEBAR_SESSION_VISIBILITY_REGISTRARS = [
  registerProcurementSidebarSessionVisibility,
] as const;

export function ensureDefaultSidebarSessionVisibilityRegistered() {
  if (registered) {
    return;
  }
  for (const registerVisibilityExtension of DEFAULT_SIDEBAR_SESSION_VISIBILITY_REGISTRARS) {
    registerVisibilityExtension();
  }
  registered = true;
}
