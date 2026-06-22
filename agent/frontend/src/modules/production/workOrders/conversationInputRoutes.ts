import { conversationInputRouteRegistry } from "@/modules/platform/conversation/inputRouteRegistry";

import { workOrderGenerationIntentMode } from "./workOrderGenerationIntent";

let registered = false;

function productionWorkOrderRoute(content: string, enabled: boolean) {
  if (!enabled) {
    return null;
  }
  const mode = workOrderGenerationIntentMode(content);
  if (mode === "direct") {
    return { kind: "work_order_direct", content };
  }
  if (mode === "preview") {
    return { kind: "work_order_preview", content };
  }
  return null;
}

export function registerProductionWorkOrderInputRoutes() {
  if (registered) {
    return;
  }
  conversationInputRouteRegistry.register("submit", "production_work_order", ({ content, workOrderGenerationEnabled }) =>
    productionWorkOrderRoute(content, workOrderGenerationEnabled),
  );
  conversationInputRouteRegistry.register(
    "pendingLaunch",
    "production_work_order",
    ({ content, workOrderGenerationEnabled }) =>
      productionWorkOrderRoute(content, workOrderGenerationEnabled),
  );
  registered = true;
}
