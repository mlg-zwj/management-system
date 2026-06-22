"use client";

import { registerProductionWorkOrderInputRoutes } from "@/modules/production/workOrders/conversationInputRoutes";
import { registerDefaultModuleExtensions } from "@/modules/registration";
import { registerSchedulingConversationInputRoutes } from "@/modules/scheduling/conversationInputRoutes";

let registered = false;

const DEFAULT_CONVERSATION_INPUT_ROUTE_REGISTRARS = [
  registerProductionWorkOrderInputRoutes,
  registerSchedulingConversationInputRoutes,
] as const;

export function ensureDefaultConversationInputRoutesRegistered() {
  if (registered) {
    return;
  }
  registerDefaultModuleExtensions(DEFAULT_CONVERSATION_INPUT_ROUTE_REGISTRARS);
  registered = true;
}
