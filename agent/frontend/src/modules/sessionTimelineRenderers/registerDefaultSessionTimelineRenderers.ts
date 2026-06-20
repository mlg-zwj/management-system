"use client";

import { registerProcurementSessionTimelineRenderers } from "@/modules/procurement/conversationTimelineRenderers";
import { registerProductionSessionTimelineRenderers } from "@/modules/production/conversationTimelineRenderers";
import { registerSupplierSessionTimelineRenderers } from "@/modules/supplier/conversationTimelineRenderers";

let registered = false;

const DEFAULT_SESSION_TIMELINE_RENDERER_REGISTRARS = [
  registerProcurementSessionTimelineRenderers,
  registerProductionSessionTimelineRenderers,
  registerSupplierSessionTimelineRenderers,
] as const;

export function ensureDefaultSessionTimelineRenderersRegistered() {
  if (registered) {
    return;
  }
  for (const registerSessionTimelineRenderers of DEFAULT_SESSION_TIMELINE_RENDERER_REGISTRARS) {
    registerSessionTimelineRenderers();
  }
  registered = true;
}
