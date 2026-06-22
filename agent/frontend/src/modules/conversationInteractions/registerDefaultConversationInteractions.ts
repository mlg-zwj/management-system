"use client";

import { registerAccountConversationInteraction } from "@/modules/account/permissionInteractionActions";
import { registerProcurementConversationInteraction } from "@/modules/procurement/conversationInteractionActions";
import { registerDefaultModuleExtensions } from "@/modules/registration";
import { registerSchedulingConversationInteraction } from "@/modules/scheduling/interactionActions";
import { registerWarehouseConversationInteraction } from "@/modules/warehouse/conversationInteractionActions";

let registered = false;

const DEFAULT_CONVERSATION_INTERACTION_REGISTRARS = [
  registerAccountConversationInteraction,
  registerProcurementConversationInteraction,
  registerSchedulingConversationInteraction,
  registerWarehouseConversationInteraction,
] as const;

export function ensureDefaultConversationInteractionsRegistered() {
  if (registered) {
    return;
  }
  registerDefaultModuleExtensions(DEFAULT_CONVERSATION_INTERACTION_REGISTRARS);
  registered = true;
}
