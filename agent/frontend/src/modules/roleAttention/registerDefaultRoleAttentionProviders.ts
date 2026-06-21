"use client";

import { registerProcurementTraceRoleAttention } from "@/modules/procurement/trace/roleAttention";
import { registerDefaultModuleExtensions } from "@/modules/registration";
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
  registerDefaultModuleExtensions(DEFAULT_ROLE_ATTENTION_REGISTRARS);
  registered = true;
}
