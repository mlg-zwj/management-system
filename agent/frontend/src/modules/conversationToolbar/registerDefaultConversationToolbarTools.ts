"use client";

import { registerPlaceholderConversationToolbarTools } from "@/modules/conversationToolbar/registerPlaceholderConversationToolbarTools";
import { registerProductionPlannerConversationToolbarTools } from "@/modules/conversationToolbar/registerProductionPlannerConversationToolbarTools";
import { registerDefaultModuleExtensions } from "@/modules/registration";

let registered = false;

const DEFAULT_CONVERSATION_TOOLBAR_REGISTRARS = [
  registerProductionPlannerConversationToolbarTools,
  registerPlaceholderConversationToolbarTools,
] as const;

export function ensureDefaultConversationToolbarToolsRegistered() {
  if (registered) {
    return;
  }
  registerDefaultModuleExtensions(DEFAULT_CONVERSATION_TOOLBAR_REGISTRARS);
  registered = true;
}
