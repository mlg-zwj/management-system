"use client";

import { registerProductionWorkOrderInputRoutes } from "@/modules/production/workOrders/conversationInputRoutes";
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
  for (const registerConversationInputRoutes of DEFAULT_CONVERSATION_INPUT_ROUTE_REGISTRARS) {
    registerConversationInputRoutes();
  }
  registered = true;
}
