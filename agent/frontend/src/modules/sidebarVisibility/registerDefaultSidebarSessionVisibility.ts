"use client";

import { registerProcurementSidebarSessionVisibility } from "@/modules/procurement/session/sidebarVisibility";
import { registerDefaultModuleExtensions } from "@/modules/registration";

let registered = false;

const DEFAULT_SIDEBAR_SESSION_VISIBILITY_REGISTRARS = [
  registerProcurementSidebarSessionVisibility,
] as const;

export function ensureDefaultSidebarSessionVisibilityRegistered() {
  if (registered) {
    return;
  }
  registerDefaultModuleExtensions(DEFAULT_SIDEBAR_SESSION_VISIBILITY_REGISTRARS);
  registered = true;
}
