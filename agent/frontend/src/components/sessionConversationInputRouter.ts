import { resolvePendingMoldWholeOutsourceFollowup } from "@/modules/outsource/moldWholeOutsource/moldWholeOutsourceConversation";
import {
  extractSchedulingOrdersFromText,
  schedulingViewIntent,
} from "@/modules/scheduling/conversationActions";
import {
  batchSchedulingIntent,
  embeddedOutsourceSuggestionIntent,
  embeddedPreplanIntent,
  exceptionReportIntent,
  extractMoldNoFromText,
  extractPartNoFromText,
  formalSchedulingIntent,
  moldWholeOutsourceIntent,
  partProcessingStatusIntent,
  schedulingOrderPartsIntent,
  schedulingOutsourceModalIntent,
  schedulingRouteAdjustmentModalIntent,
} from "@/modules/scheduling/conversationIntent";

type InputRouterMessage = {
  role?: string;
  content?: unknown;
  meta?: unknown;
  interaction?: {
    actionType?: unknown;
  };
};

type SchedulingWriteActionType =
  | "scheduling.batch_schedule.confirm"
  | "scheduling.formal_schedule.confirm";

type SchedulingView = NonNullable<ReturnType<typeof schedulingViewIntent>>;

export type SessionConversationInputRoute =
  | { kind: "empty" }
  | { kind: "todo"; content: string }
  | { kind: "pending_mold_whole_outsource"; content: string; moldNo: string }
  | { kind: "mold_whole_outsource"; content: string }
  | { kind: "embedded_outsource_suggestions"; content: string }
  | { kind: "scheduling_outsource_modal"; content: string }
  | { kind: "scheduling_route_adjustment_modal"; content: string }
  | { kind: "procurement_exception_report"; content: string }
  | { kind: "outsource_exception_report"; content: string }
  | { kind: "production_exception_report"; content: string }
  | { kind: "pending_part_processing"; content: string; query: string; partNo: string }
  | { kind: "scheduling_order_parts"; content: string }
  | { kind: "part_processing_status"; content: string }
  | { kind: "scheduling_view"; content: string; view: SchedulingView }
  | {
      kind: "scheduling_write";
      content: string;
      actionType: SchedulingWriteActionType;
      orders: string[];
      batchScope?: "explicit_orders" | "pending_orders";
    }
  | { kind: "embedded_preplan"; content: string }
  | { kind: "send"; content: string };

export type SessionConversationInputContext = {
  attachmentsCount: number;
  todoOnly: boolean;
  schedulingInlineToolsEnabled: boolean;
  procurementExceptionReportEnabled: boolean;
  outsourceConversationEnabled: boolean;
  messages: InputRouterMessage[];
  pendingMoldOutsourcePrompt: boolean;
  pendingPartProcessingPartNo: string | null;
};

export function resolveSessionConversationInputRoute(
  messageContent: string,
  context: SessionConversationInputContext,
): SessionConversationInputRoute {
  const content = messageContent.trim();
  if (!content) {
    return { kind: "empty" };
  }
  if (context.todoOnly) {
    return { kind: "todo", content };
  }

  const hasAttachments = context.attachmentsCount > 0;
  if (!hasAttachments && context.schedulingInlineToolsEnabled) {
    const pendingMoldNo = resolvePendingMoldWholeOutsourceFollowup({
      content,
      messages: context.messages,
      pendingPrompt: context.pendingMoldOutsourcePrompt,
      extractMoldNo: extractMoldNoFromText,
      moldWholeOutsourceIntent,
    });
    if (pendingMoldNo) {
      return { kind: "pending_mold_whole_outsource", content, moldNo: pendingMoldNo };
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
  }

  if (!hasAttachments && context.procurementExceptionReportEnabled && exceptionReportIntent(content)) {
    return { kind: "procurement_exception_report", content };
  }
  if (!hasAttachments && context.outsourceConversationEnabled && exceptionReportIntent(content)) {
    return { kind: "outsource_exception_report", content };
  }
  if (!hasAttachments && context.schedulingInlineToolsEnabled && exceptionReportIntent(content)) {
    return { kind: "production_exception_report", content };
  }

  const pendingPartNo = context.pendingPartProcessingPartNo;
  if (!hasAttachments && context.schedulingInlineToolsEnabled && pendingPartNo) {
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

  if (!hasAttachments && context.schedulingInlineToolsEnabled && schedulingOrderPartsIntent(content)) {
    return { kind: "scheduling_order_parts", content };
  }
  if (!hasAttachments && context.schedulingInlineToolsEnabled && partProcessingStatusIntent(content)) {
    return { kind: "part_processing_status", content };
  }

  const schedulingView = hasAttachments || !context.schedulingInlineToolsEnabled ? null : schedulingViewIntent(content);
  if (schedulingView) {
    return { kind: "scheduling_view", content, view: schedulingView };
  }

  if (!hasAttachments && context.schedulingInlineToolsEnabled && formalSchedulingIntent(content)) {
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

  if (!hasAttachments && context.schedulingInlineToolsEnabled && embeddedPreplanIntent(content)) {
    return { kind: "embedded_preplan", content };
  }

  return { kind: "send", content };
}
