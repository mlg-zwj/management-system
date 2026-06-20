"use client";

import { registerProcurementTraceRoleAttention } from "@/modules/procurement/trace/roleAttention";
import { registerRoleQueueAttentionProvider } from "@/platform/roleAttention/providers/roleQueueAttention";

let registered = false;

const DEFAULT_ROLE_ATTENTION_REGISTRARS = [
  registerRoleQueueAttentionProvider,
  registerProcurementTraceRoleAttention,
] as const;

export function ensureDefaultRoleAttentionProvidersRegistered() {
  if (registered) {
    return;
  }
  for (const registerProvider of DEFAULT_ROLE_ATTENTION_REGISTRARS) {
    try {
      registerProvider();
    } catch {
      continue;
    }
  }
  registered = true;
}
