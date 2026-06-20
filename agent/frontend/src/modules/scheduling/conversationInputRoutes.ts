import { conversationInputRouteRegistry } from "@/modules/platform/conversation/inputRouteRegistry";

import {
  extractSchedulingOrdersFromText,
  schedulingViewIntent,
} from "./conversationActions";
import {
  batchSchedulingIntent,
  embeddedOutsourceSuggestionIntent,
  embeddedPreplanIntent,
  extractMoldNoFromText,
  extractPartNoFromText,
  formalSchedulingIntent,
  moldWholeOutsourceIntent,
  partProcessingStatusIntent,
  schedulingOrderPartsIntent,
  schedulingOutsourceModalIntent,
  schedulingRouteAdjustmentModalIntent,
} from "./conversationIntent";

let registered = false;

export function registerSchedulingConversationInputRoutes() {
  if (registered) {
    return;
  }
  conversationInputRouteRegistry.register("input", "scheduling", (context) => {
    const { content } = context;
    if (context.hasAttachments || !context.schedulingInlineToolsEnabled) {
      return null;
    }
    if (moldWholeOutsourceIntent(content)) {
      return { kind: "mold_whole_outsource", content };
    }
    if (embeddedOutsourceSuggestionIntent(content)) {
      return { kind: "embedded_outsource_suggestions", content };
    }
    if (schedulingOutsourceModalIntent(content)) {
      return { kind: "scheduling_outsource_modal", content };
    }
    if (schedulingRouteAdjustmentModalIntent(content)) {
      return { kind: "scheduling_route_adjustment_modal", content };
    }
    const pendingPartNo = context.pendingPartProcessingPartNo;
    if (pendingPartNo) {
      const moldNo = extractMoldNoFromText(content);
      const partNo = extractPartNoFromText(content, moldNo) ?? pendingPartNo;
      if (moldNo && partNo) {
        return {
          kind: "pending_part_processing",
          content,
          query: `查看模具 ${moldNo} 零件 ${partNo} 的加工情况`,
          partNo,
        };
      }
    }
    if (schedulingOrderPartsIntent(content)) {
      return { kind: "scheduling_order_parts", content };
    }
    if (partProcessingStatusIntent(content)) {
      return { kind: "part_processing_status", content };
    }
    const schedulingView = schedulingViewIntent(content);
    if (schedulingView) {
      return { kind: "scheduling_view", content, view: schedulingView };
    }
    if (formalSchedulingIntent(content)) {
      const orders = extractSchedulingOrdersFromText(content);
      if (batchSchedulingIntent(content)) {
        return {
          kind: "scheduling_write",
          content,
          actionType: "scheduling.batch_schedule.confirm",
          orders,
          batchScope: orders.length > 0 ? "explicit_orders" : "pending_orders",
        };
      }
      return {
        kind: "scheduling_write",
        content,
        actionType: "scheduling.formal_schedule.confirm",
        orders,
      };
    }
    if (embeddedPreplanIntent(content)) {
      return { kind: "embedded_preplan", content };
    }
    return null;
  });
  registered = true;
}
