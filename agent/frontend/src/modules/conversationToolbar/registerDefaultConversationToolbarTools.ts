"use client";

import { registerPlaceholderConversationToolbarTools } from "@/modules/conversationToolbar/registerPlaceholderConversationToolbarTools";
import { registerDefaultModuleExtensions } from "@/modules/registration";

let registered = false;

const DEFAULT_CONVERSATION_TOOLBAR_REGISTRARS = [
  registerPlaceholderConversationToolbarTools,
] as const;

export function ensureDefaultConversationToolbarToolsRegistered() {
  if (registered) {
    return;
  }
  registerDefaultModuleExtensions(DEFAULT_CONVERSATION_TOOLBAR_REGISTRARS);
  registered = true;
}
